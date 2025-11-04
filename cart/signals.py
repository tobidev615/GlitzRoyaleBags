from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .models import CartItem


@receiver(user_logged_in)
def merge_cart_on_login(sender, request, user, **kwargs):
    """Merge session cart into DB on login, then reflect merged quantities back to session."""
    session_cart = request.session.get('cart') or {}

    # Merge into DB: upsert and sum quantities
    if session_cart:
        existing = {ci.product_id: ci for ci in CartItem.objects.filter(user=user)}
        for pid_str, qty in session_cart.items():
            pid = int(pid_str)
            qty = int(qty)
            if qty <= 0:
                continue
            obj = existing.get(pid)
            if obj:
                obj.quantity = min(obj.quantity + qty, 99)
                obj.save(update_fields=['quantity'])
            else:
                CartItem.objects.create(user=user, product_id=pid, quantity=min(qty, 99))

    # Reflect DB into session (authoritative after merge)
    merged = {}
    for item in CartItem.objects.filter(user=user):
        merged[str(item.product_id)] = int(item.quantity)
    request.session['cart'] = merged
    request.session.modified = True
