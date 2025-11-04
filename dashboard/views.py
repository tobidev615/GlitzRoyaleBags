from datetime import timedelta, datetime
from decimal import Decimal

from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models.functions import TruncDate
import json
import csv
from django.http import HttpResponse
from django.utils.text import slugify
from django.contrib import messages

from orders.models import Order, OrderItem
from catalog.models import Product, Collection
from catalog.forms import ProductForm, ProductImageFormSet, ProductVideoFormSet
from django.contrib.auth import get_user_model


User = get_user_model()


def staff_only(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


@login_required
@user_passes_test(staff_only)
def index(request):
    now = timezone.now()
    start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Parse date range from GET (?start=YYYY-MM-DD&end=YYYY-MM-DD), defaults to last 7 days
    default_start = (start_today - timedelta(days=7)).date()
    default_end = now.date()
    try:
        start_str = request.GET.get('start')
        end_str = request.GET.get('end')
        if start_str:
            start_date = datetime.strptime(start_str, '%Y-%m-%d').date()
        else:
            start_date = default_start
        if end_str:
            end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
        else:
            end_date = default_end
        if end_date < start_date:
            # swap if inverted
            start_date, end_date = end_date, start_date
    except Exception:
        start_date, end_date = default_start, default_end

    # Convert to aware datetimes (inclusive end)
    start_dt = timezone.make_aware(datetime.combine(start_date, datetime.min.time()))
    end_dt = timezone.make_aware(datetime.combine(end_date, datetime.max.time()))

    # Orders
    orders_today = Order.objects.filter(created__gte=start_today).count()
    orders_in_range = Order.objects.filter(created__range=(start_dt, end_dt)).count()

    # Revenue
    revenue_today = (
        Order.objects.filter(created__gte=start_today, paid=True).aggregate(total=Sum('total'))['total']
        or Decimal('0')
    )
    revenue_in_range = (
        Order.objects.filter(created__range=(start_dt, end_dt), paid=True).aggregate(total=Sum('total'))['total']
        or Decimal('0')
    )

    # Products sold in range
    products_sold = (
        OrderItem.objects.filter(order__created__range=(start_dt, end_dt))
        .aggregate(qty=Sum('quantity'))['qty'] or 0
    )

    # New customers in range (registered users)
    new_customers = User.objects.filter(date_joined__range=(start_dt, end_dt), is_staff=False).count()

    # Settled vs Owed
    total_settled = revenue_in_range
    total_owed = (
        Order.objects.filter(created__range=(start_dt, end_dt), paid=False).aggregate(total=Sum('total'))['total']
        or Decimal('0')
    )
    online_sales = revenue_in_range  # all sales are website for now

    # Top products (by quantity) in range
    top_products = (
        OrderItem.objects.filter(order__created__range=(start_dt, end_dt))
        .values('product_id', 'name')
        .annotate(qty=Sum('quantity'))
        .order_by('-qty')[:5]
    )

    # Low stock products
    low_stock = Product.objects.filter(stock__isnull=False, stock__lte=5).order_by('stock')[:10]

    # Recent orders (in range)
    recent_orders = Order.objects.filter(created__range=(start_dt, end_dt)).order_by('-created')[:10]

    # Daily revenue series for charts
    daily = (
        Order.objects.filter(created__range=(start_dt, end_dt), paid=True)
        .annotate(day=TruncDate('created'))
        .values('day')
        .annotate(total=Sum('total'))
        .order_by('day')
    )
    daily_labels = [d['day'].strftime('%Y-%m-%d') for d in daily]
    daily_totals = [float(d['total']) for d in daily]

    # Summary counts
    total_products = Product.objects.count()
    total_orders = Order.objects.count()
    total_customers = User.objects.filter(is_staff=False).count()

    context = {
        'orders_today': orders_today,
        'orders_in_range': orders_in_range,
        'revenue_today': revenue_today,
        'revenue_in_range': revenue_in_range,
        'top_products': top_products,
        'low_stock': low_stock,
        'recent_orders': recent_orders,
        'total_products': total_products,
        'total_orders': total_orders,
        'total_customers': total_customers,
        'start': start_date.strftime('%Y-%m-%d'),
        'end': end_date.strftime('%Y-%m-%d'),
        'products_sold': products_sold,
        'new_customers': new_customers,
        'total_settled': total_settled,
        'total_owed': total_owed,
        'online_sales': online_sales,
        'daily_labels': json.dumps(daily_labels),
        'daily_totals': json.dumps(daily_totals),
        'user_name': (request.user.get_full_name() or request.user.username),
    }
    return render(request, 'dashboard/index.html', context)


@login_required
@user_passes_test(staff_only)
def products(request):
    products = Product.objects.order_by('-created')[:50]
    return render(request, 'dashboard/products.html', {
        'products': products,
        'user_name': (request.user.get_full_name() or request.user.username),
    })


@login_required
@user_passes_test(staff_only)
def collections(request):
    message = None
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            name = request.POST.get('name', '').strip()
            slug = request.POST.get('slug', '').strip() or slugify(name)
            if name:
                Collection.objects.get_or_create(slug=slug, defaults={'name': name})
                message = 'Collection saved.'
                messages.success(request, 'Collection created.')
        elif action == 'update':
            pk = request.POST.get('id')
            name = request.POST.get('name', '').strip()
            slug_val = request.POST.get('slug', '').strip()
            if pk and name:
                try:
                    c = Collection.objects.get(pk=pk)
                    c.name = name
                    if slug_val:
                        c.slug = slug_val
                    c.save()
                    message = 'Collection updated.'
                    messages.success(request, 'Collection updated.')
                except Collection.DoesNotExist:
                    messages.error(request, 'Collection not found.')
        elif action == 'delete':
            pk = request.POST.get('id')
            if pk:
                try:
                    c = Collection.objects.get(pk=pk)
                    c.delete()
                    message = 'Collection deleted.'
                    messages.info(request, 'Collection deleted.')
                except Collection.DoesNotExist:
                    pass
    return render(request, 'dashboard/collections.html', {
        'collections': Collection.objects.order_by('name'),
        'message': message,
        'edit_id': request.GET.get('edit') or '',
        'user_name': (request.user.get_full_name() or request.user.username),
    })


@login_required
@user_passes_test(staff_only)
def product_toggle_availability(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.available = not product.available
        product.save(update_fields=['available'])
        messages.info(request, f"Availability set to {'Yes' if product.available else 'No'} for {product.name}.")
    return redirect('dashboard_products')


@login_required
@user_passes_test(staff_only)
def product_update_stock(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        try:
            new_stock = int(request.POST.get('stock', product.stock))
            if new_stock < 0:
                new_stock = 0
            if new_stock > 100000:
                new_stock = 100000
            product.stock = new_stock
            product.save(update_fields=['stock'])
            messages.success(request, f'Stock updated to {product.stock} for {product.name}.')
        except Exception:
            messages.error(request, 'Invalid stock value.')
    return redirect('dashboard_products')


@login_required
@user_passes_test(staff_only)
def orders(request):
    now = timezone.now()
    start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    default_start = (start_today - timedelta(days=7)).date()
    default_end = now.date()
    try:
        start_str = request.GET.get('start')
        end_str = request.GET.get('end')
        start_date = datetime.strptime(start_str, '%Y-%m-%d').date() if start_str else default_start
        end_date = datetime.strptime(end_str, '%Y-%m-%d').date() if end_str else default_end
        if end_date < start_date:
            start_date, end_date = end_date, start_date
    except Exception:
        start_date, end_date = default_start, default_end

    start_dt = timezone.make_aware(datetime.combine(start_date, datetime.min.time()))
    end_dt = timezone.make_aware(datetime.combine(end_date, datetime.max.time()))

    orders_qs = Order.objects.filter(created__range=(start_dt, end_dt)).order_by('-created')
    status = request.GET.get('status', 'all')
    if status == 'paid':
        orders_qs = orders_qs.filter(paid=True)
    elif status == 'unpaid':
        orders_qs = orders_qs.filter(paid=False)

    # CSV export
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="orders_{start_date}_{end_date}.csv"'
        writer = csv.writer(response)
        writer.writerow(["ID", "Created", "Customer", "Email", "Total", "Paid"]) 
        for o in orders_qs.iterator():
            writer.writerow([o.id, o.created.strftime('%Y-%m-%d %H:%M'), o.full_name, o.email, o.total, 'Yes' if o.paid else 'No'])
        return response
    revenue_paid = orders_qs.filter(paid=True).aggregate(total=Sum('total'))['total'] or Decimal('0')
    context = {
        'orders': orders_qs,
        'orders_count': orders_qs.count(),
        'revenue_paid': revenue_paid,
        'status': status,
        'start': start_date.strftime('%Y-%m-%d'),
        'end': end_date.strftime('%Y-%m-%d'),
        'user_name': (request.user.get_full_name() or request.user.username),
    }
    return render(request, 'dashboard/orders.html', context)


@login_required
@user_passes_test(staff_only)
def customers(request):
    users = User.objects.filter(is_staff=False).order_by('-date_joined')[:50]
    return render(request, 'dashboard/customers.html', {
        'customers': users,
        'user_name': (request.user.get_full_name() or request.user.username),
    })


@login_required
@user_passes_test(staff_only)
def analytics(request):
    now = timezone.now()
    start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    default_start = (start_today - timedelta(days=7)).date()
    default_end = now.date()
    try:
        start_str = request.GET.get('start')
        end_str = request.GET.get('end')
        start_date = datetime.strptime(start_str, '%Y-%m-%d').date() if start_str else default_start
        end_date = datetime.strptime(end_str, '%Y-%m-%d').date() if end_str else default_end
        if end_date < start_date:
            start_date, end_date = end_date, start_date
    except Exception:
        start_date, end_date = default_start, default_end

    start_dt = timezone.make_aware(datetime.combine(start_date, datetime.min.time()))
    end_dt = timezone.make_aware(datetime.combine(end_date, datetime.max.time()))

    revenue_in_range = (
        Order.objects.filter(created__range=(start_dt, end_dt), paid=True).aggregate(total=Sum('total'))['total']
        or Decimal('0')
    )
    daily = (
        Order.objects.filter(created__range=(start_dt, end_dt), paid=True)
        .annotate(day=TruncDate('created'))
        .values('day')
        .annotate(total=Sum('total'))
        .order_by('day')
    )
    daily_labels = [d['day'].strftime('%Y-%m-%d') for d in daily]
    daily_totals = [float(d['total']) for d in daily]
    return render(request, 'dashboard/analytics.html', {
        'revenue_in_range': revenue_in_range,
        'start': start_date.strftime('%Y-%m-%d'),
        'end': end_date.strftime('%Y-%m-%d'),
        'daily_labels': json.dumps(daily_labels),
        'daily_totals': json.dumps(daily_totals),
        'user_name': (request.user.get_full_name() or request.user.username),
    })


@login_required
@user_passes_test(staff_only)
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            instance = form.save(commit=False)
            if not instance.slug:
                instance.slug = slugify(instance.name)
            product = instance
            product.save()
            # Assign single collection
            coll = form.cleaned_data.get('collection')
            product.collections.clear()
            if coll:
                product.collections.add(coll)
            img_formset = ProductImageFormSet(request.POST, request.FILES, instance=product)
            vid_formset = ProductVideoFormSet(request.POST, request.FILES, instance=product)
            if img_formset.is_valid() and vid_formset.is_valid():
                img_formset.save()
                vid_formset.save()
                messages.success(request, 'Product created successfully.')
                return redirect('dashboard_products')
        # If form invalid, show empty formsets bound to a dummy instance
        img_formset = ProductImageFormSet(instance=Product())
        vid_formset = ProductVideoFormSet(instance=Product())
    else:
        form = ProductForm()
        img_formset = ProductImageFormSet(instance=Product())
        vid_formset = ProductVideoFormSet(instance=Product())
    return render(request, 'dashboard/product_form.html', {
        'form': form,
        'formset': img_formset,
        'videos_formset': vid_formset,
        'is_edit': False,
        'user_name': (request.user.get_full_name() or request.user.username),
    })


@login_required
@user_passes_test(staff_only)
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        img_formset = ProductImageFormSet(request.POST, request.FILES, instance=product)
        vid_formset = ProductVideoFormSet(request.POST, request.FILES, instance=product)
        if form.is_valid() and img_formset.is_valid() and vid_formset.is_valid():
            instance = form.save(commit=False)
            if not instance.slug:
                instance.slug = slugify(instance.name)
            instance.save()
            # Assign single collection
            coll = form.cleaned_data.get('collection')
            product.collections.clear()
            if coll:
                product.collections.add(coll)
            img_formset.save()
            vid_formset.save()
            messages.success(request, 'Product updated successfully.')
            return redirect('dashboard_products')
    else:
        form = ProductForm(instance=product)
        img_formset = ProductImageFormSet(instance=product)
        vid_formset = ProductVideoFormSet(instance=product)
    return render(request, 'dashboard/product_form.html', {
        'form': form,
        'formset': img_formset,
        'videos_formset': vid_formset,
        'is_edit': True,
        'product': product,
        'user_name': (request.user.get_full_name() or request.user.username),
    })


@login_required
@user_passes_test(staff_only)
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Product deleted.')
        return redirect('dashboard_products')
    return render(request, 'dashboard/product_confirm_delete.html', {
        'product': product,
        'user_name': (request.user.get_full_name() or request.user.username),
    })
