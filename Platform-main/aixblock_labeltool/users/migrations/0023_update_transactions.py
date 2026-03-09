from django.db import migrations, models
from django.utils.translation import gettext_lazy as _
from users.models import Transaction

class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('users', '0022_user_transactions'),
    ]

    operations = [
        migrations.AddField(
            model_name='transaction',
            name='status',
            field=models.CharField(
                _('status'),
                max_length=64,
                choices=Transaction.Status.choices,
                default=Transaction.Status.SUCCESS,
                null=True
            ),
        ),
    ]

   
