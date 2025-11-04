from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from decimal import Decimal
from uuid import uuid4
from catalog.models import Product
from .models import CartItem
from orders.forms import OrderForm
from orders.models import Order, OrderItem
from accounts.models import Address


def _get_cart(session):
    cart = session.get('cart')
    if cart is None:
        cart = {}
        session['cart'] = cart
    return cart


def _sync_from_db(request):
    """If user is authenticated, ensure session cart contains DB items."""
    if not request.user.is_authenticated:
        return
    cart = _get_cart(request.session)
    for item in CartItem.objects.filter(user=request.user).select_related('product'):
        pid = str(item.product_id)
        cart[pid] = max(cart.get(pid, 0), item.quantity)
    request.session.modified = True


def _sync_to_db(request):
    """Persist session cart to DB for authenticated users."""
    if not request.user.is_authenticated:
        return
    cart = _get_cart(request.session)
    existing = {ci.product_id: ci for ci in CartItem.objects.filter(user=request.user)}
    # Remove DB items that no longer exist (or are zero) in session cart
    session_pids = set()
    for pid_str, qty in cart.items():
        try:
            if int(qty) > 0:
                session_pids.add(int(pid_str))
        except Exception:
            # Ignore malformed quantities
            pass
    for pid, obj in list(existing.items()):
        if pid not in session_pids:
            obj.delete()
    for pid_str, qty in cart.items():
        pid = int(pid_str)
        if qty <= 0:
            if pid in existing:
                existing[pid].delete()
            continue
        obj = existing.get(pid)
        if obj:
            if obj.quantity != qty:
                obj.quantity = qty
                obj.save(update_fields=['quantity'])
        else:
            CartItem.objects.create(user=request.user, product_id=pid, quantity=qty)


def cart_detail(request):
    _sync_from_db(request)
    cart = _get_cart(request.session)
    items = []
    total = 0
    if cart:
        product_ids = [int(pid) for pid in cart.keys()]
        products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
        for pid_str, qty in cart.items():
            pid = int(pid_str)
            product = products.get(pid)
            if not product:
                continue
            line_total = product.price * qty
            total += line_total
            items.append({
                'product': product,
                'quantity': qty,
                'line_total': line_total,
            })
    
    # Handle checkout POST
    if request.method == 'POST' and request.user.is_authenticated:
        if not items:
            messages.error(request, 'Your cart is empty.')
            return redirect('cart_detail')
        
        form = OrderForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            order.total = total
            if not order.payment_reference:
                order.payment_reference = f"ORD-{uuid4().hex[:12].upper()}"
            order.save()
            
            # Create order items
            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item['product'],
                    price=item['product'].price,
                    quantity=item['quantity']
                )
            
            # Redirect to payment page which will launch Paystack
            return redirect('payment', order_id=order.id)
    else:
        # Prefill form if user has saved address
        initial_data = {}
        if request.user.is_authenticated:
            try:
                addr = Address.objects.filter(user=request.user, is_default=True).first()
                if addr:
                    initial_data = {
                        'full_name': addr.full_name,
                        'email': request.user.email,
                        'address1': addr.address1,
                        'address2': addr.address2,
                        'city': addr.city,
                        'state': addr.state,
                        'postal_code': addr.postal_code,
                        'country': addr.country,
                    }
                else:
                    initial_data = {'email': request.user.email}
            except Exception:
                initial_data = {'email': request.user.email}
        form = OrderForm(initial=initial_data)
    
    context = {
        'items': items,
        'total': total,
        'form': form,
        'user': request.user,
    }
    return render(request, 'cart.html', context)


@require_POST
def add_to_cart(request, product_id):
    _sync_from_db(request)
    product = get_object_or_404(Product, id=product_id, available=True)
    qty = int(request.POST.get('quantity', 1) or 1)
    qty = max(1, min(qty, 99))
    cart = _get_cart(request.session)
    current = cart.get(str(product.id), 0)
    # Cap by available stock
    new_qty = min(current + qty, product.stock if product.stock is not None else current + qty)
    cart[str(product.id)] = max(0, new_qty)
    request.session.modified = True
    _sync_to_db(request)
    next_url = request.POST.get('next') or reverse('cart_detail')
    return redirect(next_url)


@require_POST
def update_cart(request, product_id):
    _sync_from_db(request)
    cart = _get_cart(request.session)
    qty = int(request.POST.get('quantity', 1) or 1)
    key = str(product_id)
    if qty <= 0:
        cart.pop(key, None)
    else:
        # Cap by available stock
        product = get_object_or_404(Product, id=product_id, available=True)
        capped = min(qty, product.stock if product.stock is not None else qty)
        cart[key] = max(1, min(capped, 99))
    request.session.modified = True
    _sync_to_db(request)
    return redirect('cart_detail')


@require_POST
def remove_from_cart(request, product_id):
    _sync_from_db(request)
    cart = _get_cart(request.session)
    cart.pop(str(product_id), None)
    request.session.modified = True
    _sync_to_db(request)
    return redirect('cart_detail')
