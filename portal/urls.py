"""Fakultet veb-portali URL marshrutlari."""

from django.urls import path

from . import views

app_name = 'portal'

urlpatterns = [
    path('', views.home, name='home'),
    path('about', views.about, name='about'),
    path('about/', views.about),
    path('departments', views.departments, name='departments'),
    path('departments/', views.departments),
    path('departments/<slug:slug>', views.department_detail, name='department_detail'),
    path('departments/<slug:slug>/', views.department_detail),
    path('programs', views.programs, name='programs'),
    path('programs/', views.programs),
    path('programs/<slug:slug>/', views.program_detail, name='program_detail'),
    path('students', views.students, name='students'),
    path('students/', views.students),
    path('science', views.science, name='science'),
    path('science/', views.science),
    path('news', views.news, name='news'),
    path('news/', views.news),
    path('news/<slug:slug>/', views.news_detail, name='news_detail'),
    path('contact', views.contact, name='contact'),
    path('contact/', views.contact),
    path('admin-api/presign-pdf/', views.admin_presign_pdf, name='admin_presign_pdf'),
]
