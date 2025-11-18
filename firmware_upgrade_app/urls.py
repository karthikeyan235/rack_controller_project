from django.urls import path
from . import views


urlpatterns = [

    # path('processor_upgrade/', views.processor_bin_file_upload, name='processor_bin_file_upload'),
    # path('controller_upgrade/', views.controller_bin_file_upload, name='controller_bin_file_upload'),
    path('dual-upload/', views.dual_bin_file_upload, name='dual_bin_file_upload'),
    path('hups_upgrade/', views.hups_bin_file_upload, name='hups_bin_file_upload'),
    path('controller_download/', views.controller_download_file, name='controller_download_file'),
    path('processor_download/', views.processor_download_file, name='processor_download_file'),
    path('hups_download/', views.hups_download_file, name='hups_download_file'),
    path('firmware_upgrade_logs/', views.firmware_upgrade_logs, name='firmware_upgrade_logs'),
    path('firmware_upgrade_logs_api/', views.firmware_upgrade_logs_api, name='firmware_upgrade_logs_api'),
    path('reset/', views.reset, name='reset'),

]