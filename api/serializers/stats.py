# api/serializers/admin_stats.py
from rest_framework import serializers

class SuperAdminStatsSerializer(serializers.Serializer):
    clinics_total = serializers.IntegerField()
    clinics_active = serializers.IntegerField()
    clinics_active_percent = serializers.FloatField()

    clinics_created_this_month = serializers.IntegerField()
    clinic_requests_pending = serializers.IntegerField()

    avg_response_days = serializers.FloatField(allow_null=True)

    users_total = serializers.IntegerField()
    users_created_this_week = serializers.IntegerField()

    window = serializers.DictField()  # ex: {"today": "...", "week_start": "...", "month_start": "..."}

class ReceptionistStatsSerializer(serializers.Serializer):
    patients_count = serializers.IntegerField()
    doctors_count = serializers.IntegerField()
    demandes_total = serializers.IntegerField()
    demandes_pending = serializers.IntegerField()
    
class DoctorStatsSerializer(serializers.Serializer):
    total_consultations = serializers.IntegerField()
    finished_consultations = serializers.IntegerField()
    total_revenue_month = serializers.FloatField()
    currency = serializers.CharField()
    
class PatientStatsSerializer(serializers.Serializer):
    total_consultations = serializers.IntegerField()
    total_cancelled = serializers.IntegerField()
    total_invoices = serializers.IntegerField()