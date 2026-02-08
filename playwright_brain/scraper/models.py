from django.db import models

class Product(models.Model):
    name = models.CharField(max_length=500)
    brand = models.CharField(max_length=200, null=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    code = models.CharField(max_length=100, unique=True)
    images = models.JSONField(default=list)
    specifications = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name