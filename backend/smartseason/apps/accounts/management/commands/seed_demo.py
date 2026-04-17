import datetime

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Role, User
from apps.fields.models import Field, Stage
from apps.updates.models import FieldUpdate


DEMO_USERS = [
    {
        "username": "admin",
        "email": "admin@smartseason.com",
        "password": "Admin@1234",
        "role": Role.ADMIN,
        "first_name": "Admin",
        "last_name": "User",
    },
    {
        "username": "agent1",
        "email": "agent1@smartseason.com",
        "password": "Agent@1234",
        "role": Role.AGENT,
        "first_name": "Alice",
        "last_name": "Agent",
    },
    {
        "username": "agent2",
        "email": "agent2@smartseason.com",
        "password": "Agent@1234",
        "role": Role.AGENT,
        "first_name": "Bob",
        "last_name": "Agent",
    },
]


def _today(offset=0):
    return datetime.date.today() - datetime.timedelta(days=offset)


class Command(BaseCommand):
    help = "Seed the database with demo data."

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Seeding demo users...")
        users = {}
        for data in DEMO_USERS:
            user, created = User.objects.get_or_create(
                email=data["email"],
                defaults={
                    "username": data["username"],
                    "role": data["role"],
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "is_active": True,
                },
            )
            if created:
                user.set_password(data["password"])
                user.save()
                self.stdout.write(f"  Created {user.email}")
            else:
                self.stdout.write(f"  Already exists: {user.email}")
            users[data["username"]] = user

        admin = users["admin"]
        agent1 = users["agent1"]
        agent2 = users["agent2"]

        self.stdout.write("Seeding demo fields...")

        demo_fields = [
            {
                "name": "North Maize Plot",
                "crop_type": "Maize",
                "planting_date": _today(60),
                "stage": Stage.GROWING,
                "assigned_to": agent1,
            },
            {
                "name": "South Wheat Field",
                "crop_type": "Wheat",
                "planting_date": _today(100),
                "stage": Stage.READY,
                "assigned_to": agent1,
            },
            {
                "name": "East Barley Plot",
                "crop_type": "Barley",
                "planting_date": _today(130),
                "stage": Stage.HARVESTED,
                "assigned_to": agent1,
            },
            {
                "name": "West Sorghum Field",
                "crop_type": "Sorghum",
                "planting_date": _today(10),
                "stage": Stage.PLANTED,
                "assigned_to": agent2,
            },
            {
                "name": "Central Millet Plot",
                "crop_type": "Millet",
                "planting_date": _today(55),
                "stage": Stage.GROWING,
                "assigned_to": agent2,
            },
            {
                "name": "Hilltop Sunflower Field",
                "crop_type": "Sunflower",
                "planting_date": _today(95),
                "stage": Stage.READY,
                "assigned_to": agent2,
            },
            {
                "name": "Riverside Cassava Plot",
                "crop_type": "Cassava",
                "planting_date": _today(15),
                "stage": Stage.PLANTED,
                "assigned_to": None,  # unassigned
            },
            {
                "name": "Plateau Beans Field",
                "crop_type": "Beans",
                "planting_date": _today(70),
                "stage": Stage.GROWING,
                "assigned_to": agent1,
            },
        ]

        created_fields = []
        for data in demo_fields:
            field, created = Field.objects.get_or_create(
                name=data["name"],
                defaults={
                    "crop_type": data["crop_type"],
                    "planting_date": data["planting_date"],
                    "stage": data["stage"],
                    "assigned_to": data["assigned_to"],
                    "created_by": admin,
                },
            )
            if created:
                self.stdout.write(f"  Created field: {field.name}")
            else:
                self.stdout.write(f"  Already exists: {field.name}")
            created_fields.append((field, data))

        self.stdout.write("Seeding demo field updates...")
        for field, data in created_fields:
            agent = data.get("assigned_to")
            if agent is None:
                continue
            # Create a stage update entry if the stage is past planted
            if data["stage"] in (Stage.GROWING, Stage.READY, Stage.HARVESTED):
                if not FieldUpdate.objects.filter(field=field).exists():
                    FieldUpdate.objects.create(
                        field=field,
                        agent=agent,
                        stage=data["stage"],
                        notes=f"Demo update: {field.name} moved to {data['stage']}.",
                    )
                    self.stdout.write(f"  Created update for: {field.name}")

        self.stdout.write(self.style.SUCCESS("Demo seeding complete."))
