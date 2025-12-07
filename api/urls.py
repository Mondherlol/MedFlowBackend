# api/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ClinicViewSet, UserAccountViewSet, ServiceViewSet,
    DoctorViewSet, ReceptionistViewSet, AdminClinicViewSet, PatientViewSet, ClinicRequestViewSet,
    ClinicScheduleViewSet, ConsultationViewSet, SuperAdminStatsViewSet,  DoctorScheduleViewSet,
    ConsultationRequestViewSet, ContactMessageViewSet, SpecialiteViewSet
)
from .views_auth import RefreshView, MeView, LoginUserView, LoginSuperAdminView
from .views_auth import CreateSuperAdminView
from api.views.auth_password import ChangePasswordView, PasswordResetRequestView, PasswordResetConfirmView, AdminForcePasswordChangeView
from api.view_ai import SymptomTriageAPIView
from .views.invoice import ClinicInvoicesAPIView, MarkInvoicePaidOfflineAPIView, ManualInvoiceCreateAPIView, InvoiceByConsultationAPIView
from .views.payment import CheckoutFromConsultationAPIView, StripeWebhookAPIView, MyPaymentsAPIView, ManualPaymentAPIView, ConfirmStripePaymentAPIView
from .views.auto_diagnostic import AutoDiagnosticViewSet
from api.views.clinic_stripe import ClinicStripeConfigAPIView
from api.views.receptionist_stats import ReceptionistStatsAPIView
from api.views.doctor_stats import DoctorStatsAPIView
from api.views.patient_stats import PatientStatsAPIView
router = DefaultRouter()
router.register(r"clinics", ClinicViewSet, basename="clinic")
router.register(r"users", UserAccountViewSet, basename="user")
router.register(r"doctors", DoctorViewSet, basename="doctor")
router.register(r"receptionists", ReceptionistViewSet, basename="receptionist")
router.register(r"admin-clinics", AdminClinicViewSet, basename="admin-clinic")
router.register(r"patients", PatientViewSet, basename="patient")
router.register(r"clinic-requests", ClinicRequestViewSet, basename="clinic-request")
router.register(r"services", ServiceViewSet, basename="service")
router.register(r"clinic-schedules", ClinicScheduleViewSet, basename="clinic-schedule")
router.register(r"doctor-schedules", DoctorScheduleViewSet, basename="doctor-schedule")
router.register(r"consultations", ConsultationViewSet, basename="consultation")
router.register(r"superadmin-stats", SuperAdminStatsViewSet, basename="super-admin-stats")
router.register(r"consultation-requests", ConsultationRequestViewSet, basename="consultation-request")
router.register(r"contact-messages", ContactMessageViewSet, basename="contact-message")
router.register(r"specialites", SpecialiteViewSet, basename="specialite")
router.register(r"auto-diagnostics", AutoDiagnosticViewSet, basename="auto-diagnostic")



urlpatterns = [
    path("", include(router.urls)),
    path("auth/super-login/", LoginSuperAdminView.as_view(), name="auth-super-login"),
    path("auth/login/", LoginUserView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/password/request/", PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("auth/password/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
    path("auth/password/change/", ChangePasswordView.as_view(), name="password-change"),
    path("auth/password/admin-force-change/", AdminForcePasswordChangeView.as_view(), name="admin-force-password-change"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("utils/create-superadmin/", CreateSuperAdminView.as_view(), name="create-superadmin"),
    path("ai/triage/", SymptomTriageAPIView.as_view()),
    path("payments/checkout/", CheckoutFromConsultationAPIView.as_view(), name="payments-checkout"),
    #path("payments/webhook/", StripeWebhookAPIView.as_view(), name="stripe-webhook"),
    path("payments/my/", MyPaymentsAPIView.as_view(), name="payments-my"),
    path("payments/manual/", ManualPaymentAPIView.as_view(), name="payments-manual"),
    path("payments/confirm/", ConfirmStripePaymentAPIView.as_view(), name="payments-confirm"),
    path("invoices/clinic/", ClinicInvoicesAPIView.as_view(), name="clinic-invoices"),
    path("invoices/<str:invoice_id>/mark-paid-offline/", MarkInvoicePaidOfflineAPIView.as_view(), name="invoice-mark-paid-offline"),
    path("invoices/manual-create/", ManualInvoiceCreateAPIView.as_view(), name="manual-invoice-create"),
    path("clinics/<str:clinic_id>/stripe-config/", ClinicStripeConfigAPIView.as_view(), name="clinic-stripe-config"),
    path("clinics/me/stripe/",ClinicStripeConfigAPIView.as_view(),name="clinic-stripe-config"),
    path("receptionist/stats/", ReceptionistStatsAPIView.as_view(), name="receptionist-stats"),
    path("doctor/stats/", DoctorStatsAPIView.as_view(), name="doctor-stats"),
    path("patient/stats/", PatientStatsAPIView.as_view(), name="patient-stats"),
    path("invoices/consultation/<str:consultation_id>/", InvoiceByConsultationAPIView.as_view(), name="invoices-by-consultation"),
]
