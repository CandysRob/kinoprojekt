from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('cinema', '0006_booking_status_choices'),
    ]

    operations = [
        # Filmi otsing ilma täpitähtedeta: UNACCENT('Põhjatäht') = 'Pohjataht'
        UnaccentExtension(),
    ]
