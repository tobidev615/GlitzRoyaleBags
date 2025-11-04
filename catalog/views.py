from django.shortcuts import render, get_object_or_404
from .models import Product, Category, Collection
from django.core.paginator import Paginator
from django.db import models

# Create your views here.

def home(request):
    # Prefer a dedicated 'New Arrivals' collection if present; otherwise fall back to recent products
    new_arrivals_collection = Collection.objects.filter(slug='new-arrivals').first()
    if new_arrivals_collection:
        new_arrivals_products = Product.objects.filter(available=True, collections=new_arrivals_collection).order_by('-created')[:12]
    else:
        new_arrivals_products = Product.objects.none()
    categories = Category.objects.all().order_by('name')[:6]
    context = {
        'new_arrivals_products': new_arrivals_products,
        'new_arrivals_collection': new_arrivals_collection,
        'all_products_preview': Product.objects.filter(available=True).order_by('name')[:4],
        'categories': categories,
    }
    return render(request, 'home.html', context)

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, available=True)
    return render(request, 'product_detail.html', {'product': product})

def product_list(request):
    qs = Product.objects.filter(available=True)
    q = (request.GET.get('q') or '').strip()
    sort = (request.GET.get('sort') or 'name')
    if q:
        qs = qs.filter(models.Q(name__icontains=q) | models.Q(description__icontains=q))

    sort_map = {
        'name': 'name',
        'price_asc': 'price',
        'price_desc': '-price',
        'newest': '-created',
    }
    qs = qs.order_by(sort_map.get(sort, 'name'))

    paginator = Paginator(qs, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'catalog_list.html', {
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'title': 'All Products',
        'q': q,
        'sort': sort,
    })

def category_products(request, slug):
    category = get_object_or_404(Category, slug=slug)
    qs = Product.objects.filter(available=True, category=category)
    q = (request.GET.get('q') or '').strip()
    sort = (request.GET.get('sort') or 'name')
    if q:
        qs = qs.filter(models.Q(name__icontains=q) | models.Q(description__icontains=q))

    sort_map = {
        'name': 'name',
        'price_asc': 'price',
        'price_desc': '-price',
        'newest': '-created',
    }
    qs = qs.order_by(sort_map.get(sort, 'name'))

    paginator = Paginator(qs, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'category.html', {
        'category': category,
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'title': category.name,
        'q': q,
        'sort': sort,
    })

def collection_products(request, slug):
    collection = get_object_or_404(Collection, slug=slug)
    qs = Product.objects.filter(available=True, collections=collection)
    q = (request.GET.get('q') or '').strip()
    sort = (request.GET.get('sort') or 'name')
    if q:
        qs = qs.filter(models.Q(name__icontains=q) | models.Q(description__icontains=q))

    sort_map = {
        'name': 'name',
        'price_asc': 'price',
        'price_desc': '-price',
        'newest': '-created',
    }
    qs = qs.order_by(sort_map.get(sort, 'name'))

    paginator = Paginator(qs, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'collection.html', {
        'collection': collection,
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'title': collection.name,
        'q': q,
        'sort': sort,
    })