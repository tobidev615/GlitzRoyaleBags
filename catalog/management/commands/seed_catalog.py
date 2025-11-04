from decimal import Decimal
from io import BytesIO
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from catalog.models import Category, Product
from typing import Optional


CATEGORIES = [
    {"name": "Handbags", "slug": "handbags", "description": "Elegant handbags"},
    {"name": "Backpacks", "slug": "backpacks", "description": "Versatile backpacks"},
    {"name": "Totes", "slug": "totes", "description": "Stylish tote bags"},
]

PRODUCTS = [
    {
        "category_slug": "handbags",
        "name": "Ariana Leather Handbag",
        "slug": "ariana-leather-handbag",
        "price": "129.99",
        "description": "Premium leather with gold-tone hardware",
        "stock": 15,
        "image_url": "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=800&auto=format&fit=crop",
    },
    {
        "category_slug": "handbags",
        "name": "Ella Mini Crossbody",
        "slug": "ella-mini-crossbody",
        "price": "79.50",
        "description": "Compact crossbody for essentials",
        "stock": 30,
        "image_url": "https://images.unsplash.com/photo-1520975980471-6bcd50b7a9a0?w=800&auto=format&fit=crop",
    },
    {
        "category_slug": "backpacks",
        "name": "Urban Commuter Backpack",
        "slug": "urban-commuter-backpack",
        "price": "89.00",
        "description": "Laptop sleeve and water-resistant fabric",
        "stock": 20,
        "image_url": "https://images.unsplash.com/photo-1526178611184-1a3b66de1f6a?w=800&auto=format&fit=crop",
    },
    {
        "category_slug": "backpacks",
        "name": "Traveler Daypack",
        "slug": "traveler-daypack",
        "price": "99.00",
        "description": "Lightweight daypack with multiple pockets",
        "stock": 25,
        "image_url": "https://images.unsplash.com/photo-1520975922284-7b683f4b20b0?w=800&auto=format&fit=crop",
    },
    {
        "category_slug": "totes",
        "name": "Sofia Canvas Tote",
        "slug": "sofia-canvas-tote",
        "price": "54.95",
        "description": "Everyday tote with inner zip pocket",
        "stock": 40,
        "image_url": "https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=800&auto=format&fit=crop",
    },
    {
        "category_slug": "totes",
        "name": "Marin Shopper Tote",
        "slug": "marin-shopper-tote",
        "price": "64.00",
        "description": "Roomy shopper with reinforced handles",
        "stock": 35,
        "image_url": "https://images.unsplash.com/photo-1545243424-0ce743321e11?w=800&auto=format&fit=crop",
    },
]


def fetch_image_content(url: str) -> Optional[ContentFile]:
    try:
        # Many CDNs block default Python user agents; set a common UA
        req = Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
            },
        )
        resp = urlopen(req, timeout=20)
        data = resp.read()
        return ContentFile(data)
    except (HTTPError, URLError, TimeoutError):
        return None


def fetch_first_available(urls) -> Optional[ContentFile]:
    for u in urls:
        cf = fetch_image_content(u)
        if cf is not None:
            return cf
    return None


class Command(BaseCommand):
    help = "Seed categories and products with demo images"

    def handle(self, *args, **options):
        # Categories
        for c in CATEGORIES:
            obj, created = Category.objects.get_or_create(
                slug=c["slug"],
                defaults={"name": c["name"], "description": c["description"]},
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created category: {obj.name}"))

        # Products
        for p in PRODUCTS:
            try:
                cat = Category.objects.get(slug=p["category_slug"])
            except Category.DoesNotExist:
                self.stdout.write(self.style.WARNING(f"Missing category for product: {p['name']}"))
                continue

            prod, created = Product.objects.get_or_create(
                slug=p["slug"],
                defaults={
                    "category": cat,
                    "name": p["name"],
                    "description": p["description"],
                    "price": Decimal(p["price"]),
                    "stock": p["stock"],
                    "available": True,
                },
            )

            # Attach image if missing: try primary then fallbacks (deterministic placeholder by slug)
            if not prod.image:
                fallbacks = [
                    p.get("image_url"),
                    f"https://picsum.photos/seed/{p['slug']}/800/800",
                    f"https://placehold.co/800x800?text={p['name'].replace(' ', '+')}",
                ]
                # filter Nones
                fallbacks = [u for u in fallbacks if u]
                img_cf = fetch_first_available(fallbacks)
                if img_cf is not None:
                    filename = f"{prod.slug}.jpg"
                    prod.image.save(filename, img_cf, save=True)
                    self.stdout.write(self.style.SUCCESS(f"Attached image for: {prod.name}"))
                else:
                    self.stdout.write(self.style.WARNING(f"Failed to fetch image for: {prod.name}"))

            if created:
                self.stdout.write(self.style.SUCCESS(f"Created product: {prod.name}"))
            else:
                self.stdout.write(f"Exists: {prod.name}")

        self.stdout.write(self.style.SUCCESS("Seeding complete."))
