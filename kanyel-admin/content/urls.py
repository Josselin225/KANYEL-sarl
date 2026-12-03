from rest_framework.routers import DefaultRouter

from .views import (
    AdminUserViewSet,
    ArticleViewSet,
    AuditLogEntryViewSet,
    ChangeOwnPasswordView,
    ContactMessageAdminViewSet,
    ContactMessageCreateView,
    CredentialViewSet,
    DepartmentImageViewSet,
    DepartmentVideoViewSet,
    DepartmentViewSet,
    FAQViewSet,
    GalleryItemViewSet,
    IncrementVisitView,
    JobApplicationAdminViewSet,
    JobApplicationCreateView,
    JobOfferViewSet,
    LoginView,
    HealthView,
    LogoutView,
    NewsletterSubscriberAdminViewSet,
    NewsletterSubscriberCreateView,
    PartnerViewSet,
    PropertyImageViewSet,
    PropertyViewSet,
    PropertyVisitRequestAdminViewSet,
    PropertyVisitRequestCreateView,
    QuoteRequestAdminViewSet,
    QuoteRequestCreateView,
    RealisationImageViewSet,
    RealisationViewSet,
    SearchView,
    SiteSettingsView,
    StatViewSet,
    TestimonialViewSet,
    VisitStatsView,
)
from django.urls import path, include

router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="department")
router.register("credentials", CredentialViewSet, basename="credential")
router.register("gallery", GalleryItemViewSet, basename="gallery-item")
router.register("properties", PropertyViewSet, basename="property")
router.register("property-images", PropertyImageViewSet, basename="property-image")
router.register("testimonials", TestimonialViewSet, basename="testimonial")
router.register("messages", ContactMessageAdminViewSet, basename="message-admin")
router.register("stats", StatViewSet, basename="stat")
router.register("partners", PartnerViewSet, basename="partner")
router.register("department-images", DepartmentImageViewSet, basename="department-image")
router.register("department-videos", DepartmentVideoViewSet, basename="department-video")
router.register("jobs", JobOfferViewSet, basename="job-offer")
router.register("job-applications", JobApplicationAdminViewSet, basename="job-application-admin")
router.register("realisations", RealisationViewSet, basename="realisation")
router.register("realisation-images", RealisationImageViewSet, basename="realisation-image")
router.register("articles", ArticleViewSet, basename="article")
router.register("faqs", FAQViewSet, basename="faq")
router.register("quote-requests", QuoteRequestAdminViewSet, basename="quote-request-admin")
router.register("property-visit-requests", PropertyVisitRequestAdminViewSet, basename="property-visit-request-admin")
router.register("newsletter-subscribers", NewsletterSubscriberAdminViewSet, basename="newsletter-subscriber-admin")
router.register("admin-users", AdminUserViewSet, basename="admin-user")
router.register("audit-log", AuditLogEntryViewSet, basename="audit-log")

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("auth/login/", LoginView.as_view(), name="admin-login"),
    path("auth/change-password/", ChangeOwnPasswordView.as_view(), name="change-password"),
    path("auth/logout/", LogoutView.as_view(), name="admin-logout"),
    path("settings/", SiteSettingsView.as_view(), name="site-settings"),
    path("contact/", ContactMessageCreateView.as_view(), name="contact-create"),
    path("applications/", JobApplicationCreateView.as_view(), name="application-create"),
    path("devis/", QuoteRequestCreateView.as_view(), name="quote-request-create"),
    path("visite-bien/", PropertyVisitRequestCreateView.as_view(), name="property-visit-request-create"),
    path("newsletter/", NewsletterSubscriberCreateView.as_view(), name="newsletter-create"),
    path("visit/", IncrementVisitView.as_view(), name="visit-increment"),
    path("visit-stats/", VisitStatsView.as_view(), name="visit-stats"),
    path("search/", SearchView.as_view(), name="search"),
    path("", include(router.urls)),
]
