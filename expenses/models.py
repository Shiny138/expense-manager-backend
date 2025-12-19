from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal


class Group(models.Model):
    name = models.CharField(max_length=255)
    members = models.ManyToManyField(User, related_name='expense_groups')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Expense(models.Model):
    class SplitType(models.TextChoices):
        EQUAL = 'EQUAL', 'Equal'
        EXACT = 'EXACT', 'Exact Amount'
        PERCENT = 'PERCENT', 'Percentage'

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='expenses')
    payer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='paid_expenses')
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    split_type = models.CharField(max_length=10, choices=SplitType.choices)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.description} - {self.amount}"


class ExpenseSplit(models.Model):
    """
    Represents how much a specific user owes for a specific expense.
    """
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name='splits')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount_owed = models.DecimalField(max_digits=12, decimal_places=2)

    # Optional: store input details for audit (e.g., the original %)
    share_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = ('expense', 'user')