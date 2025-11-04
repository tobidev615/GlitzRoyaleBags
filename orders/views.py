from django.shortcuts import render
from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from decimal import Decimal
from django.conf import settings
from django.contrib import messages
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4

from catalog.models import Product
from cart.models import CartItem
from .models import Order, OrderItem
from .forms import OrderForm
from accounts.models import Address


def _session_cart(request):
    return request.session.get('cart') or {}


@login_required
def checkout(request):
    cart = _session_cart(request)
    if not cart:
        return redirect('cart_detail')

    # Build line items
    product_ids = [int(pid) for pid in cart.keys()]
    products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
    items = []
    total = Decimal('0.00')
    for pid_str, qty in cart.items():
        pid = int(pid_str)
        product = products.get(pid)
        if not product:
            continue
        qty = int(qty)
        line_total = product.price * qty
        total += line_total
        items.append({
            'product': product,
            'quantity': qty,
            'line_total': line_total,
        })

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid() and items:
            data = form.cleaned_data
            order = Order.objects.create(
                user=request.user,
                full_name=data['full_name'],
                email=data['email'],
                address1=data['address1'],
                address2=data.get('address2',''),
                city=data['city'],
                state=data.get('state',''),
                postal_code=data['postal_code'],
                country=data['country'],
                total=total,
                paid=False,
            )
            # Create OrderItems and decrement stock
            for it in items:
                p = it['product']
                q = it['quantity']
                OrderItem.objects.create(
                    order=order,
                    product=p,
                    name=p.name,
                    price=p.price,
                    quantity=q,
                )
                if p.stock is not None:
                    p.stock = max(0, p.stock - q)
                    p.save(update_fields=['stock'])

            # Optionally save address
            if request.POST.get('save_address') == 'on':
                Address.objects.create(
                    user=request.user,
                    full_name=order.full_name,
                    email=order.email,
                    address1=order.address1,
                    address2=order.address2,
                    city=order.city,
                    state=order.state,
                    postal_code=order.postal_code,
                    country=order.country,
                )

            # Keep cart until payment step completes
            return redirect('payment', order_id=order.id)
    else:
        # Prefill form from user if possible
        initial = {
            'full_name': request.user.get_full_name() or request.user.username,
            'email': request.user.email,
        }
        # Use most recent address if present
        last_addr = Address.objects.filter(user=request.user).order_by('-created').first()
        if last_addr:
            initial.update({
                'address1': last_addr.address1,
                'address2': last_addr.address2,
                'city': last_addr.city,
                'state': last_addr.state,
                'postal_code': last_addr.postal_code,
                'country': last_addr.country,
            })
        form = OrderForm(initial=initial)

    return render(request, 'orders/checkout.html', {
        'form': form,
        'items': items,
        'total': total,
    })


@login_required
def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'orders/confirmation.html', {'order': order})


@login_required
def payment(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    # Render a page that launches Paystack Inline from the client
    if not order.payment_reference:
        order.payment_reference = f"ORD-{order.id}-{uuid4().hex[:8].upper()}"
        order.save(update_fields=['payment_reference'])
    amount_kobo = int(Decimal(order.total) * 100)
    context = {
        'order': order,
        'paystack_public_key': getattr(settings, 'PAYSTACK_PUBLIC_KEY', ''),
        'paystack_currency': getattr(settings, 'PAYSTACK_CURRENCY', 'NGN'),
        'amount_kobo': amount_kobo,
    }
    return render(request, 'orders/payment.html', context)


@login_required
def paystack_verify(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    reference = request.GET.get('reference') or request.GET.get('ref')
    if not reference:
        messages.error(request, 'Missing payment reference.')
        return redirect('payment', order_id=order.id)

    secret_key = getattr(settings, 'PAYSTACK_SECRET_KEY', '')
    if not secret_key:
        messages.error(request, 'Payment verification not configured.')
        return redirect('payment', order_id=order.id)

    url = f'https://api.paystack.co/transaction/verify/{reference}'
    req = Request(url, headers={
        'Authorization': f'Bearer {secret_key}',
        'Content-Type': 'application/json'
    })
    try:
        resp = urlopen(req)
        data = json.loads(resp.read().decode('utf-8'))
    except HTTPError as e:
        try:
            err_body = e.read().decode('utf-8')
        except Exception:
            err_body = str(e)
        messages.error(request, f'Payment verification failed: {err_body}')
        return redirect('payment', order_id=order.id)

    status = data.get('data', {}).get('status')
    amount_paid = data.get('data', {}).get('amount')  # in kobo
    currency = data.get('data', {}).get('currency')
    expected_amount = int(Decimal(order.total) * 100)

    expected_currency = getattr(settings, 'PAYSTACK_CURRENCY', 'NGN')
    ref_matches = (not order.payment_reference) or (reference == order.payment_reference)
    if status == 'success' and amount_paid == expected_amount and currency == expected_currency and ref_matches:
        order.paid = True
        order.payment_reference = reference
        order.save(update_fields=['paid', 'payment_reference'])
        # Clear cart
        request.session['cart'] = {}
        request.session.modified = True
        CartItem.objects.filter(user=request.user).delete()
        messages.success(request, 'Payment successful!')
        return redirect('order_confirmation', order_id=order.id)

    messages.error(request, 'Payment not verified. Please try again or contact support.')
    return redirect('payment', order_id=order.id)


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created')
    return render(request, 'orders/history.html', {'orders': orders})

# Create your views here.
