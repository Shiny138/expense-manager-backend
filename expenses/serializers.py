# expenses/serializers.py
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Group, Expense

# 1. Add this User Serializer (so we can see member details)
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username']

# 2. Add this Group Serializer (THIS WAS MISSING)
class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ['id', 'name', 'members']

# ... (Keep your existing ExpenseInputSerializer and SimplifyResponseSerializer below) ...
class ExpenseInputSerializer(serializers.Serializer):
    payer_id = serializers.IntegerField(required=False)
    description = serializers.CharField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    split_type = serializers.ChoiceField(choices=Expense.SplitType.choices)
    splits = serializers.ListField(child=serializers.DictField())


class ExpenseListSerializer(serializers.ModelSerializer):
    payer_name = serializers.CharField(source='payer.username', read_only=True)

    class Meta:
        model = Expense
        fields = ['id', 'description', 'amount', 'payer_name', 'created_at']

class SimplifyResponseSerializer(serializers.Serializer):
    from_user = serializers.IntegerField()
    to_user = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)