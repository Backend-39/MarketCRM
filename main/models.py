from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models, transaction
from pathlib import Path
from PIL import Image
import io
import barcode
from barcode.writer import ImageWriter
import re

from .functions import generate_barcode, send_sms, number_to_month


User = settings.AUTH_USER_MODEL

class Branch(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name
    
class Unit(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=100)
    brand = models.CharField(max_length=100, null=True, blank=True)
    price = models.FloatField(validators=[MinValueValidator(0.0)])
    amount = models.FloatField(validators=[MinValueValidator(0.0)], default=0.0)
    unit = models.ForeignKey(Unit, on_delete=models.SET_NULL, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    bar_code = models.TextField(null=True, blank=True)


    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.bar_code:
            self.bar_code = generate_barcode()
        return super().save(*args, **kwargs)

    def _get_barcode_object(self):
        """bar_code asosida python-barcode obyektini qaytaradi."""
        if not self.bar_code:
            raise ValueError("Bu mahsulotda bar code yo'q")

        code = self.bar_code.strip()
        # 12-13 xonali raqam bo'lsa EAN-13, aks holda Code128 (istalgan matn uchun)
        fmt = "ean13" if code.isdigit() and len(code) in (12, 13) else "code128"
        return barcode.get(fmt, code, writer=ImageWriter())
        
    @staticmethod
    def _safe_filename(text: str) -> str:
        """Fayl nomida mumkin bo'lmagan belgilarni olib tashlaydi, bo'shliqni _ ga almashtiradi."""
        text = re.sub(r'[\\/:*?"<>|]', "", text.strip())
        return re.sub(r"\s+", "_", text)
    
    def open_bar_code_img(self):
        """Rasmni diskka saqlamasdan, xotirada yaratib ekranda ochadi."""
        buffer = io.BytesIO()
        self._get_barcode_object().write(buffer)
        buffer.seek(0)
        Image.open(buffer).show()

    def save_bar_code_img(self, folder: str = "barcodes") -> str:
        desktop = Path.home() / "OneDrive\\Desktop"
        desktop.mkdir(parents=True, exist_ok=True)

        parts = [self._safe_filename(self.name)]
        if self.brand:
            parts.append(self._safe_filename(self.brand))
        filename = "_".join(p for p in parts if p)

        # Kutubxona .png kengaytmasini o'zi qo'shadi
        return self._get_barcode_object().save(str(desktop / filename))


class IDC(models.Model):
    last_id = models.IntegerField(validators=[MinValueValidator(10000000)])

    def __str__(self):
        return str(self.last_id)

class Client(models.Model):
    name = models.CharField(max_length=100)
    shop_name = models.CharField(max_length=255, blank=True, null=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    debt = models.FloatField(validators=[MinValueValidator(0.0)], default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    user_id = models.IntegerField(validators=[MinValueValidator(1000000)])


    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.user_id is not None:
            return super().save(*args, **kwargs)

        with transaction.atomic():
            counter = IDC.objects.select_for_update().first()

            if counter is None:
                raise ValueError("IDC hisoblagichi bazada mavjud emas.")

            if counter.last_id > 99_999_999:
                raise ValueError("8 xonali ID uchun joy qolmagan.")

            self.user_id = counter.last_id
            counter.last_id += 1
            counter.save(update_fields=["last_id"])

            return super().save(*args, **kwargs)


class ClientMsg(models.Model):
    class MsgType(models.TextChoices):
        COMPLAINT = 'complaint', 'complaint'
        SUGGESTION = 'suggestion', 'suggestion'

    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    type = models.CharField(max_length=20, choices=MsgType.choices)
    msg = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.type} | {self.msg[:20]} | {self.created_at}"

class ClientOrder(models.Model):
    product_name = models.CharField(max_length=255)
    product_brand = models.CharField(max_length=255)
    client_number = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.product_name} | {self.product_brand} | {self.created_at}'

    def send_sms(self):
        msg = "Assalomu alaykum."
        msg += "\nSizni Barokat Marketdan bezovta qilmoqdamiz."
        msg += f"\nSiz {self.created_at.year}, {self.created_at.day}-{number_to_month(self.created_at.month)} kuni qilgan buyurtmangiz:"
        msg += f"\n\tNomi: {self.product_name}"
        msg += f"\n\tBrendi: {self.product_brand}"
        msg += f"\nDo'konimizga keltirildi. Istasingiz kelib ko'rishingiz mumkin."
        msg += f"\n\nBarokat Market."
        send_sms(self.client_number, msg)



class Sale(models.Model):
    class SaleStatusChoices(models.TextChoices):
        OPEN = 'open', 'open'
        FINISHED = 'finished', 'finished'
    
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    total_price = models.FloatField(validators=[MinValueValidator(0.0)], default=0.0)
    paid_price = models.FloatField(validators=[MinValueValidator(0.0)], default=0.0)
    debt_price = models.FloatField(validators=[MinValueValidator(0.0)], default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)

    status = models.CharField(choices=SaleStatusChoices.choices, default=SaleStatusChoices.OPEN)

    def __str__(self):
        return f"{self.client} | {self.status} | {self.created_at}"

    @property
    def get_total_price(self):
        items = self.sale_items.all()
        result = 0   
        for item in items:
            result += item.total_price
        return result


class SaleItem(models.Model):
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='sale_items')
    amount = models.SmallIntegerField(validators=[MinValueValidator(0)])
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='sale_items')

    def __str__(self):
        return f"{self.product.name} - {self.product.brand} | {self.amount} {self.product.unit.name}"

    @property
    def total_price(self):
        return self.product.price * self.amount


    
class PayDebt(models.Model):
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.FloatField(default=0.0)
    description = models.CharField(null=True, blank=True, max_length=255)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
  
    def __str__(self):
        return f"{self.client.name} -- {self.amount}"

class ImportProduct(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    amount = models.FloatField(validators=[MinValueValidator(0.0)], default=0.0)
    buy_price = models.FloatField(validators=[MinValueValidator(0.0)])
    sell_price = models.FloatField(validators=[MinValueValidator(0.0)])
    description = models.CharField(max_length=255, null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product.name} -- {self.amount} -- {self.branch} -- {self.user}"

