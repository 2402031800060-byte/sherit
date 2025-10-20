from __future__ import annotations
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.api.models import ServiceCategory, ServiceTask, ProviderProfile


class Command(BaseCommand):
    help = "Seed database with sample categories, tasks, and providers"

    def handle(self, *args, **options):
        if ServiceCategory.objects.exists():
            self.stdout.write(self.style.WARNING("Data already exists. Skipping."))
            return

        categories = [
            ("Electrical", "plug"),
            ("Plumbing", "wrench"),
            ("Cleaning", "sparkles"),
            ("Carpentry", "hammer"),
            ("Appliance Repair", "cog"),
            ("Salon at Home", "scissors"),
        ]
        category_objs = []
        for name, icon in categories:
            category_objs.append(ServiceCategory.objects.create(name=name, icon=icon))
        self.stdout.write(self.style.SUCCESS(f"Created {len(category_objs)} categories"))

        tasks_data = [
            ("Fan installation", 500, 60, 0),
            ("Light fixture replacement", 300, 45, 0),
            ("Leak fix", 400, 60, 1),
            ("Clogged drain", 350, 50, 1),
            ("Deep cleaning 1BHK", 2000, 240, 2),
            ("Sofa shampoo", 800, 120, 2),
            ("Door hinge repair", 250, 40, 3),
            ("Furniture assembly", 700, 120, 3),
            ("Washing machine repair", 600, 90, 4),
            ("Fridge not cooling", 700, 120, 4),
            ("Men's haircut", 200, 30, 5),
            ("Kids haircut", 150, 25, 5),
        ]
        task_objs = []
        for title, price, mins, cat_idx in tasks_data:
            task_objs.append(
                ServiceTask.objects.create(
                    category=category_objs[cat_idx],
                    title=title,
                    base_price=price,
                    estimated_duration_minutes=mins,
                    description=f"{title} by trained professionals.",
                )
            )
        self.stdout.write(self.style.SUCCESS(f"Created {len(task_objs)} tasks"))

        provider_info = [
            ("alice", 5.0, 120, True, 12.9716, 77.5946),
            ("bob", 4.6, 88, True, 28.7041, 77.1025),
            ("charlie", 4.8, 102, True, 19.0760, 72.8777),
            ("daisy", 4.5, 75, False, 13.0827, 80.2707),
            ("edgar", 4.7, 96, True, 22.5726, 88.3639),
            ("fiona", 4.9, 110, True, 23.0225, 72.5714),
        ]

        # Assign each provider a couple of tasks matching their likely category
        for idx, (username, rating, jobs_completed, verified, lat, lon) in enumerate(provider_info):
            user = User.objects.create_user(username=username, password="password123")
            prof = ProviderProfile.objects.create(
                user=user,
                rating=rating,
                jobs_completed=jobs_completed,
                is_verified=verified,
                phone=f"+91-90000{idx:03d}",
                latitude=lat,
                longitude=lon,
            )
            # Attach 2 tasks per provider
            prof.tasks.add(task_objs[idx % len(task_objs)])
            prof.tasks.add(task_objs[(idx + 6) % len(task_objs)])

        self.stdout.write(self.style.SUCCESS("Created 6 providers with tasks"))
        self.stdout.write(self.style.SUCCESS("Seeding complete."))
