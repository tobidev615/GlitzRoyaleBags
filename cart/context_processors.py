from catalog.models import Product


def cart_count(request):
    cart = request.session.get('cart') or {}
    try:
        total_items = sum(int(qty) for qty in cart.values())
    except Exception:
        total_items = 0

    # Build a light preview (max 3 items)
    preview = []
    subtotal = 0
    try:
        ids = [int(pid) for pid in list(cart.keys())[:6]]
        products = {p.id: p for p in Product.objects.filter(id__in=ids)}
        count = 0
        for pid_str, qty in cart.items():
            if count >= 3:
                break
            pid = int(pid_str)
            p = products.get(pid)
            if not p:
                continue
            qty = int(qty)
            line_total = p.price * qty
            subtotal += line_total
            preview.append({
                'name': p.name,
                'slug': p.slug,
                'image': getattr(p.image, 'url', ''),
                'price': p.price,
                'quantity': qty,
                'line_total': line_total,
            })
            count += 1
    except Exception:
        pass

    return {"cart_count": total_items, "mini_cart_items": preview, "mini_cart_subtotal": subtotal}
