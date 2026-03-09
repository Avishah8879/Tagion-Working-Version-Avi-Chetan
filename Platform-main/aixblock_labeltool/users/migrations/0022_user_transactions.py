from django.db import migrations, models
from django.utils.translation import gettext_lazy as _


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('users', '0021_20241121_add_is_labeler'),
    ]

    operations = [
        migrations.CreateModel(
            name='Transaction',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('user_id', models.IntegerField(verbose_name=_('user id'), null=True)),
                ('order_id', models.IntegerField(verbose_name=_('order id'), null=True)),
                ('amount', models.FloatField(verbose_name=_('amount'), null=True)),
                ('description', models.CharField(max_length=255, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name=_('created at'))),
                ('updated_at', models.DateTimeField(auto_now_add=True, null=True, verbose_name=_('updated at'))),
                ('deleted_at', models.DateTimeField(null=True, verbose_name=_('deleted at'))),
                ('wallet_address', models.CharField(max_length=255, null=True)),
                ('unit', models.CharField(
                    max_length=50,
                    null=True,
                    verbose_name=_('unit'),
                    choices=[
                        ('usdc', _('Usdc')),
                        ('usd', _('Usd')),
                        ('sol', _('Sol'))
                    ]
                )),
                ('network', models.CharField(
                    max_length=50,
                    null=True,
                    verbose_name=_('network'),
                    choices=[
                        ('fiat', _('Fiat')),
                        ('paypal', _('Paypal')),
                        ('solana', _('Solana'))
                    ]
                )),
                ('type', models.CharField(
                    max_length=50,
                    null=True,
                    verbose_name=_('type'),
                    choices=[
                        ('rent_compute', _('Rent compute')),
                        ('refund_compute', _('Refund compute')),
                        ('rent_model', _('Rent model')),
                        ('refund_model', _('Refund model')),
                        ('withdraw', _('Withdraw'))
                    ]
                )),
            ],
        ),
    ]
