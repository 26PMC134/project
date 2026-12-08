import os
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.conf import settings
from PIL import Image, ImageDraw, ImageFont
from store.models import Category, IPhoneModel, Product


class Command(BaseCommand):
    help = "Seed database with Categories, iPhone Models, Sample Products, Images, and Admin user."

    def handle(self, *args, **options):
        self.stdout.write("Starting iCaseHub database seeding...")

        # 1. Create Media Directory
        media_products_dir = os.path.join(settings.MEDIA_ROOT, 'products')
        os.makedirs(media_products_dir, exist_ok=True)

        # 2. Create a superuser only when an explicit password is provided.
        admin_password = os.environ.get('DJANGO_SEED_ADMIN_PASSWORD')
        admin_user = User.objects.filter(username='admin').first()
        if admin_user and admin_password:
            admin_user.set_password(admin_password)
            admin_user.save(update_fields=['password'])
            self.stdout.write(self.style.SUCCESS("Updated superuser 'admin'."))
        elif admin_user:
            self.stdout.write("Superuser 'admin' already exists.")
        elif admin_password:
            User.objects.create_superuser(
                'admin',
                'admin@icasehub.example',
                admin_password,
            )
            self.stdout.write(self.style.SUCCESS("Created superuser 'admin'."))
        else:
            self.stdout.write(
                self.style.WARNING(
                    "No default admin account created. Run `python manage.py "
                    "createsuperuser` or set DJANGO_SEED_ADMIN_PASSWORD."
                )
            )

        # Demo credentials are restricted to local development.
        if settings.DEBUG and not User.objects.filter(username='student').exists():
            student = User.objects.create_user('student', 'student@example.com', 'student123')
            student.first_name = "MCA"
            student.last_name = "Student"
            student.save()
            self.stdout.write(self.style.SUCCESS("Created demo customer: student / student123"))
        elif not settings.DEBUG:
            self.stdout.write("Skipping demo customer because DEBUG is disabled.")

        # 3. Categories
        categories_data = [
            ("Silicone Cases", "Silky soft-touch silicone exterior with microfiber inner lining to protect against scratches."),
            ("Transparent Cases", "Ultra-clear non-yellowing polycarbonate showing off your iPhone's original color."),
            ("MagSafe Cases", "Integrated neodymium magnetic array for seamless wireless charging and snap-on accessories."),
            ("Leather Cases", "Supple European genuine leather finish that develops a rich, unique patina over time."),
            ("Shockproof Cases", "Military-grade 12ft drop protection with air-cushioned corners and reinforced bumper."),
            ("Premium Cases", "Aviation-grade aluminum accents, titanium luster, and high-end scratch-resistant matte back."),
            ("Slim Cases", "Ultra-thin 0.8mm featherweight profile offering scratch defense without added bulk."),
            ("Designer Cases", "Curated contemporary artistic prints, matte geometric aesthetics, and elegant minimalist patterns."),
        ]

        cat_objs = {}
        for name, desc in categories_data:
            cat, _ = Category.objects.get_or_create(name=name, defaults={'description': desc})
            cat_objs[name] = cat
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(cat_objs)} Categories."))

        # 4. iPhone Models (All strictly Apple iPhone)
        models_data = [
            # iPhone 17
            ("iPhone 17 Pro Max", "iPhone 17 Series", 24),
            ("iPhone 17 Pro", "iPhone 17 Series", 23),
            ("iPhone 17 Air", "iPhone 17 Series", 22),
            ("iPhone 17", "iPhone 17 Series", 21),
            # iPhone 16
            ("iPhone 16 Pro Max", "iPhone 16 Series", 20),
            ("iPhone 16 Pro", "iPhone 16 Series", 19),
            ("iPhone 16 Plus", "iPhone 16 Series", 18),
            ("iPhone 16", "iPhone 16 Series", 17),
            # iPhone 15
            ("iPhone 15 Pro Max", "iPhone 15 Series", 16),
            ("iPhone 15 Pro", "iPhone 15 Series", 15),
            ("iPhone 15 Plus", "iPhone 15 Series", 14),
            ("iPhone 15", "iPhone 15 Series", 13),
            # iPhone 14
            ("iPhone 14 Pro Max", "iPhone 14 Series", 12),
            ("iPhone 14 Pro", "iPhone 14 Series", 11),
            ("iPhone 14 Plus", "iPhone 14 Series", 10),
            ("iPhone 14", "iPhone 14 Series", 9),
            # iPhone 13
            ("iPhone 13 Pro Max", "iPhone 13 Series", 8),
            ("iPhone 13 Pro", "iPhone 13 Series", 7),
            ("iPhone 13", "iPhone 13 Series", 6),
            # iPhone 12
            ("iPhone 12 Pro Max", "iPhone 12 Series", 5),
            ("iPhone 12 Pro", "iPhone 12 Series", 4),
            ("iPhone 12", "iPhone 12 Series", 3),
            # iPhone 11
            ("iPhone 11 Pro Max", "iPhone 11 Series", 2),
            ("iPhone 11 Pro", "iPhone 11 Series", 1),
            ("iPhone 11", "iPhone 11 Series", 0),
        ]

        model_objs = {}
        for name, series, prio in models_data:
            m, _ = IPhoneModel.objects.get_or_create(
                name=name,
                defaults={'series': series, 'order_priority': prio, 'description': f"Compatible back cases for Apple {name}."}
            )
            model_objs[name] = m
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(model_objs)} iPhone Models."))

        # 5. Image Generator Helper
        def generate_case_image(filename, bg_color, accent_color, label_text, has_magsafe=False):
            filepath = os.path.join(media_products_dir, filename)
            if os.path.exists(filepath):
                return f"products/{filename}"

            width, height = 600, 600
            img = Image.new("RGBA", (width, height), (248, 250, 252, 255))
            draw = ImageDraw.Draw(img)

            # Draw outer shadow
            shadow_offset = 12
            draw.rounded_rectangle(
                [175 + shadow_offset, 65 + shadow_offset, 425 + shadow_offset, 535 + shadow_offset],
                radius=42,
                fill=(203, 213, 225, 140)
            )

            # Draw iPhone Case Body
            draw.rounded_rectangle(
                [175, 65, 425, 535],
                radius=42,
                fill=bg_color,
                outline=accent_color,
                width=4
            )

            # Camera bump on top left
            draw.rounded_rectangle(
                [195, 85, 290, 180],
                radius=20,
                fill=(15, 23, 42, 220),
                outline=(255, 255, 255, 60),
                width=2
            )
            # Camera lens circles
            draw.ellipse([205, 95, 235, 125], fill=(30, 41, 59), outline=(71, 85, 105), width=2)
            draw.ellipse([250, 95, 280, 125], fill=(30, 41, 59), outline=(71, 85, 105), width=2)
            draw.ellipse([205, 140, 235, 170], fill=(30, 41, 59), outline=(71, 85, 105), width=2)
            draw.ellipse([255, 145, 275, 165], fill=(245, 158, 11)) # flash

            # MagSafe Ring
            if has_magsafe:
                # Ring center
                draw.ellipse([250, 260, 350, 360], outline=(255, 255, 255, 180), width=5)
                # Bottom alignment stroke
                draw.rounded_rectangle([296, 370, 304, 395], radius=4, fill=(255, 255, 255, 180))

            # Apple Logo Placeholder / Case branding
            draw.text((255, 460), "iCaseHub", fill=(255, 255, 255, 200))
            draw.text((235, 485), label_text[:20], fill=(255, 255, 255, 160))

            img.save(filepath, "PNG")
            return f"products/{filename}"

        # 6. Sample Products List (25 products matching all categories & various models)
        products_seed = [
            # 1. MagSafe Cases
            {
                "name": "MagSafe Pure Clear Armor Case",
                "category": "Transparent Cases",
                "model": "iPhone 15 Pro",
                "price": Decimal("1499.00"),
                "discount_price": Decimal("999.00"),
                "stock": 35,
                "rating": Decimal("4.9"),
                "is_featured": True,
                "bg_color": (226, 232, 240),
                "accent_color": (13, 148, 136),
                "magsafe": True,
                "desc": "Ultra-clear Bayer polycarbonate backing engineered with embedded 38-magnet MagSafe ring. High optical transparency resists UV yellowing for over 2 years."
            },
            {
                "name": "MagSafe Frosted Matte Case",
                "category": "MagSafe Cases",
                "model": "iPhone 16 Pro Max",
                "price": Decimal("1699.00"),
                "discount_price": Decimal("1199.00"),
                "stock": 28,
                "rating": Decimal("4.8"),
                "is_featured": True,
                "bg_color": (30, 41, 59),
                "accent_color": (13, 148, 136),
                "magsafe": True,
                "desc": "Smudge-resistant anti-fingerprint frosted backplate paired with an ultra-strong MagSafe magnetic core. Enhanced tactile titanium alloy button covers."
            },
            {
                "name": "Liquid Silicone Soft Case",
                "category": "Silicone Cases",
                "model": "iPhone 14 Pro Max",
                "price": Decimal("1299.00"),
                "discount_price": Decimal("899.00"),
                "stock": 42,
                "rating": Decimal("4.7"),
                "is_featured": True,
                "bg_color": (15, 118, 110),
                "accent_color": (20, 184, 166),
                "magsafe": False,
                "desc": "Crafted from food-grade liquid silicone with a silky soft-touch feel. Inside, a plush microfiber lining protects the delicate glass back of your iPhone."
            },
            {
                "name": "Italian Saddle Leather Case",
                "category": "Leather Cases",
                "model": "iPhone 15 Pro Max",
                "price": Decimal("1999.00"),
                "discount_price": Decimal("1499.00"),
                "stock": 18,
                "rating": Decimal("4.9"),
                "is_featured": True,
                "bg_color": (120, 53, 15),
                "accent_color": (180, 83, 9),
                "magsafe": True,
                "desc": "Specially tanned full-grain European leather that feels soft to the touch and develops a handsome, rich patina over time. Features machined aluminum buttons."
            },
            {
                "name": "Military Armor Shockproof Case",
                "category": "Shockproof Cases",
                "model": "iPhone 16 Pro",
                "price": Decimal("1599.00"),
                "discount_price": Decimal("1099.00"),
                "stock": 30,
                "rating": Decimal("4.8"),
                "is_featured": True,
                "bg_color": (17, 24, 39),
                "accent_color": (13, 148, 136),
                "magsafe": True,
                "desc": "Engineered for harsh drops with MIL-STD-810G certified corner airbags. Raised 1.5mm bezels guard the camera lenses and Super Retina XDR display."
            },
            {
                "name": "Midnight Matte Slim Case",
                "category": "Slim Cases",
                "model": "iPhone 15",
                "price": Decimal("999.00"),
                "discount_price": Decimal("699.00"),
                "stock": 50,
                "rating": Decimal("4.6"),
                "is_featured": True,
                "bg_color": (30, 41, 59),
                "accent_color": (100, 116, 139),
                "magsafe": False,
                "desc": "At just 0.8mm thin, this featherlight case preserves the true slim profile of your iPhone 15 while defending against key scratches and tabletop abrasions."
            },
            {
                "name": "Aviation Titanium Edge Case",
                "category": "Premium Cases",
                "model": "iPhone 16 Pro",
                "price": Decimal("2199.00"),
                "discount_price": Decimal("1699.00"),
                "stock": 15,
                "rating": Decimal("5.0"),
                "is_featured": True,
                "bg_color": (51, 65, 85),
                "accent_color": (20, 184, 166),
                "magsafe": True,
                "desc": "Luxury minimalist aesthetic with real brushed titanium outer perimeter and optical clear toughened glass backing. The pinnacle of iPhone case craftsmanship."
            },
            {
                "name": "Geometric Abstract Designer Case",
                "category": "Designer Cases",
                "model": "iPhone 14 Pro",
                "price": Decimal("1399.00"),
                "discount_price": Decimal("949.00"),
                "stock": 22,
                "rating": Decimal("4.7"),
                "is_featured": False,
                "bg_color": (76, 29, 149),
                "accent_color": (139, 92, 246),
                "magsafe": False,
                "desc": "Vibrant IMD in-mold decorative art print sealed beneath a high-gloss scratch-proof enamel layer. Colors stay vivid and never fade or peel."
            },
            {
                "name": "Alpine Pine Silicone Case",
                "category": "Silicone Cases",
                "model": "iPhone 13 Pro",
                "price": Decimal("1199.00"),
                "discount_price": Decimal("799.00"),
                "stock": 25,
                "rating": Decimal("4.6"),
                "is_featured": False,
                "bg_color": (20, 83, 45),
                "accent_color": (34, 197, 94),
                "magsafe": False,
                "desc": "Deep forest pine tone with non-slip grip silicone texture. Precision cutouts for speakers and Lightning port."
            },
            {
                "name": "MagSafe Crystal Armor Case",
                "category": "MagSafe Cases",
                "model": "iPhone 17 Pro Max",
                "price": Decimal("1899.00"),
                "discount_price": Decimal("1399.00"),
                "stock": 40,
                "rating": Decimal("4.9"),
                "is_featured": True,
                "bg_color": (241, 245, 249),
                "accent_color": (13, 148, 136),
                "magsafe": True,
                "desc": "Designed ahead of time for the upcoming iPhone 17 Pro Max flagships. Featuring ultra-durable diamond-hardened crystal backing and next-gen MagSafe."
            },
            {
                "name": "Slim Fit Sandstone Case",
                "category": "Slim Cases",
                "model": "iPhone 13",
                "price": Decimal("899.00"),
                "discount_price": Decimal("599.00"),
                "stock": 30,
                "rating": Decimal("4.5"),
                "is_featured": False,
                "bg_color": (71, 85, 105),
                "accent_color": (148, 163, 184),
                "magsafe": False,
                "desc": "Tactile sandstone coating offers superior grip that eliminates slippery hand drops. Ultra-thin profile slips into pockets effortlessly."
            },
            {
                "name": "Heavy Duty Holster Armor Case",
                "category": "Shockproof Cases",
                "model": "iPhone 12 Pro Max",
                "price": Decimal("1499.00"),
                "discount_price": Decimal("999.00"),
                "stock": 19,
                "rating": Decimal("4.7"),
                "is_featured": False,
                "bg_color": (15, 23, 42),
                "accent_color": (245, 158, 11),
                "magsafe": False,
                "desc": "Dual-layer hybrid TPU and polycarbonate construction with integrated kickstand for hands-free video watching and landscape FaceTime calls."
            },
            {
                "name": "Vintage Cognac Leather Case",
                "category": "Leather Cases",
                "model": "iPhone 14",
                "price": Decimal("1799.00"),
                "discount_price": Decimal("1299.00"),
                "stock": 16,
                "rating": Decimal("4.8"),
                "is_featured": False,
                "bg_color": (146, 64, 14),
                "accent_color": (217, 119, 6),
                "magsafe": True,
                "desc": "Rich vintage tan leather casing with precision stitching and raised lip around camera frame for comprehensive scratch protection."
            },
            {
                "name": "Aurora Prism Designer Case",
                "category": "Designer Cases",
                "model": "iPhone 15 Plus",
                "price": Decimal("1299.00"),
                "discount_price": Decimal("899.00"),
                "stock": 25,
                "rating": Decimal("4.6"),
                "is_featured": False,
                "bg_color": (134, 25, 143),
                "accent_color": (217, 70, 239),
                "magsafe": False,
                "desc": "Holographic gradient finish that shimmers into rainbow hues when caught in sunlight. Designed for those who want their iPhone to turn heads."
            },
            {
                "name": "MagSafe Carbon Fiber Hybrid",
                "category": "Premium Cases",
                "model": "iPhone 16",
                "price": Decimal("1899.00"),
                "discount_price": Decimal("1349.00"),
                "stock": 20,
                "rating": Decimal("4.9"),
                "is_featured": False,
                "bg_color": (24, 24, 27),
                "accent_color": (13, 148, 136),
                "magsafe": True,
                "desc": "Real woven aramid fiber backplate offering 5x the strength of steel at the same weight. Bulletproof luxury style meets daily utility."
            },
            {
                "name": "Deep Plum Silicone Case",
                "category": "Silicone Cases",
                "model": "iPhone 12",
                "price": Decimal("1099.00"),
                "discount_price": Decimal("699.00"),
                "stock": 35,
                "rating": Decimal("4.4"),
                "is_featured": False,
                "bg_color": (88, 28, 135),
                "accent_color": (168, 85, 247),
                "magsafe": False,
                "desc": "Rich purple plum silicone exterior with soft microfiber inner core. Clean, ergonomic, and easy to wipe clean."
            },
            {
                "name": "Ultra-Clear Anti-Scratch Case",
                "category": "Transparent Cases",
                "model": "iPhone 11",
                "price": Decimal("999.00"),
                "discount_price": Decimal("599.00"),
                "stock": 40,
                "rating": Decimal("4.5"),
                "is_featured": False,
                "bg_color": (241, 245, 249),
                "accent_color": (148, 163, 184),
                "magsafe": False,
                "desc": "Durable hybrid clear case designed to keep your iPhone 11 looking fresh and protected with reinforced shock absorbing bumper edges."
            },
            {
                "name": "AirShield MagSafe Ultra Case",
                "category": "MagSafe Cases",
                "model": "iPhone 17 Pro",
                "price": Decimal("1799.00"),
                "discount_price": Decimal("1299.00"),
                "stock": 30,
                "rating": Decimal("4.9"),
                "is_featured": True,
                "bg_color": (30, 41, 59),
                "accent_color": (20, 184, 166),
                "magsafe": True,
                "desc": "Next-generation aerodynamic case designed for iPhone 17 Pro with heat-dissipating graphite channels and instant magnetic lock."
            },
            {
                "name": "Minimalist Featherweight Case",
                "category": "Slim Cases",
                "model": "iPhone 17 Air",
                "price": Decimal("1199.00"),
                "discount_price": Decimal("799.00"),
                "stock": 35,
                "rating": Decimal("4.7"),
                "is_featured": True,
                "bg_color": (51, 65, 85),
                "accent_color": (148, 163, 184),
                "magsafe": False,
                "desc": "Tailored for the ultra-thin iPhone 17 Air chassis. Maintains impossible slimness while shielding against daily abrasions."
            },
            {
                "name": "Rugged Bumper Defense Case",
                "category": "Shockproof Cases",
                "model": "iPhone 11 Pro",
                "price": Decimal("1199.00"),
                "discount_price": Decimal("749.00"),
                "stock": 25,
                "rating": Decimal("4.6"),
                "is_featured": False,
                "bg_color": (24, 24, 27),
                "accent_color": (239, 68, 68),
                "magsafe": False,
                "desc": "Tough multi-layer drop defense with non-slip side ribbing to keep your iPhone 11 Pro securely in your palm."
            },
            {
                "name": "Black Nappa Leather Case",
                "category": "Leather Cases",
                "model": "iPhone 16 Plus",
                "price": Decimal("1899.00"),
                "discount_price": Decimal("1399.00"),
                "stock": 22,
                "rating": Decimal("4.8"),
                "is_featured": False,
                "bg_color": (17, 24, 39),
                "accent_color": (100, 116, 139),
                "magsafe": True,
                "desc": "Supple black nappa leather wrapped around an ultra-rigid polycarbonate shell. Built with metallic black button covers."
            },
            {
                "name": "Smoked Translucent Matte Case",
                "category": "Transparent Cases",
                "model": "iPhone 15 Pro",
                "price": Decimal("1399.00"),
                "discount_price": Decimal("949.00"),
                "stock": 32,
                "rating": Decimal("4.7"),
                "is_featured": False,
                "bg_color": (51, 65, 85),
                "accent_color": (13, 148, 136),
                "magsafe": True,
                "desc": "Semi-transparent smoked matte acrylic back provides a sleek, muted look that resists oil and grease from daily use."
            },
        ]

        created_count = 0
        for i, item in enumerate(products_seed, start=1):
            cat = cat_objs.get(item["category"])
            model = model_objs.get(item["model"])
            if not cat or not model:
                continue

            # Generate visual image
            filename = f"case_{i}_{item['model'].lower().replace(' ', '_')}.png"
            img_rel_path = generate_case_image(
                filename,
                item["bg_color"],
                item["accent_color"],
                item["name"],
                has_magsafe=item["magsafe"]
            )

            product, created = Product.objects.get_or_create(
                name=item["name"],
                iphone_model=model,
                defaults={
                    "category": cat,
                    "description": item["desc"],
                    "price": item["price"],
                    "discount_price": item["discount_price"],
                    "stock": item["stock"],
                    "rating": item["rating"],
                    "is_featured": item["is_featured"],
                    "is_available": True,
                    "image": img_rel_path,
                }
            )
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f"Successfully seeded {created_count} new iPhone case products!"))
        self.stdout.write(self.style.SUCCESS("All seed data complete! Ready for evaluation."))
