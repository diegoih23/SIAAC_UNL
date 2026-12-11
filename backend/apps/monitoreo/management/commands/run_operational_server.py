"""Servidor Django de prototipo con MQTT iniciado en el mismo proceso."""
from django.core import management
from django.core.management.base import BaseCommand

from apps.monitoreo.operational_runtime import (
    start_operational_services,
    stop_operational_services,
)


class Command(BaseCommand):
    help = "Inicia Django sin autoreloader y con el receptor MQTT compartido."

    def add_arguments(self, parser):
        parser.add_argument("--addrport", default="0.0.0.0:8000")

    def handle(self, *args, **options):
        start_operational_services()
        try:
            management.call_command(
                "runserver",
                options["addrport"],
                use_reloader=False,
                verbosity=1,
            )
        finally:
            stop_operational_services()
