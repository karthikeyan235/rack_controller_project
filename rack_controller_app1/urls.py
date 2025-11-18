from django.urls import path
from . import views

from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

urlpatterns = [
    path('rc_json_data/', views.rc_json_data, name='json_data'),
    path('receive_image/', views.receive_image, name='receive_image'),
    path('', views.login_view, name='login'),
    path('device_signup/', views.device_signup_view, name='device_signup'),
    path('download-template/', views.download_excel_template, name='download_excel_template'),
    path('user_signup/', views.user_signup_view, name='user_signup'),
    path('logout/', views.logout_view, name='logout'),
    path('map/', views.map, name='map'),
    path('map_api/', views.map_api, name='map_api'),
    path('dashboard/<str:DeviceID>', views.dashboard, name='dashboard'),
    path('dashboard_api/<str:DeviceID>', views.dashboard_api, name='dashboard_api'),
    path('mapped/', views.mapped, name='mapped'),
    path('userdevicemapping/', views.userdevicemapping, name='userdevicemapping'),
    path('siteSettings/', views.siteSettings, name='siteSettings'),
    path('edit/<str:DeviceID>/', views.edit_device, name='edit_device'),
    path('delete/<str:DeviceID>/', views.delete_device, name='delete_device'),
    path('login-details/', views.login_details_list, name='login_details_list'),
    path('login-details/edit/<str:user_id>/<str:DeviceID>/', views.edit_login_detail, name='edit_login_detail'),
    path('login-details/delete/<str:user_id>/<str:DeviceID>/', views.delete_login_detail, name='delete_login_detail'), 

    path('rack_temp_events/<str:DeviceID>/', views.rack_temperature_events, name='rack_temperature_events'),
    path('ambient_temp_events/<str:DeviceID>/', views.ambient_temperature_events, name='ambient_temperature_events'),
    path('ath_humidity_events/<str:DeviceID>/', views.ath_humidity_events, name='ath_humidity_events'),
    path('ath_temperature_events/<str:DeviceID>/', views.ath_temperature_events, name='ath_temperature_events'),

    path('smoke_sensor_events/<str:DeviceID>/', views.smoke_sensor_events, name='smoke_sensor_events'),

    path('flood_sensor_events/<str:DeviceID>/', views.flood_sensor_events, name='flood_sensor_events'),
    path('water_leakage_sensor_events/<str:DeviceID>/', views.water_leakage_sensor_events, name='water_leakage_sensor_events'),
    path('door_sensor_events/<str:DeviceID>/', views.door_sensor_events, name='door_sensor_events'),

    path('door_blocking_logs/<str:DeviceID>/', views.door_blocking_logs, name='door_blocking_logs'),

    path('door_master_key_logs/<str:DeviceID>/', views.door_master_key_logs, name='door_master_key_logs'),
    path('hups_logs/<str:DeviceID>/', views.hups_logs, name='hups_logs'),


    path('door_user_photo_logs/<str:DeviceID>/', views.door_user_photo_logs, name='door_user_photo_logs'),
    path('door_master_photo_logs/<str:DeviceID>/', views.door_master_photo_logs, name='door_master_photo_logs'),

    path('user_login_details_list/', views.user_login_details_list, name='user_login_details_list'),

    path('user-login-details/edit/<str:username>/', views.edit_user_login_detail, name='edit_user_login_detail'),
    path('user-login-details/delete/<str:username>/', views.delete_user_login_detail, name='delete_user_login_detail'),
    path('door_accessed_during_poweroff_logs/<str:DeviceID>/', views.door_accessed_during_poweroff_logs, name='door_accessed_during_poweroff_logs'),

    path('UPSparamterspage/<str:DeviceID>/', views.UPSparamterspage, name='UPSparamterspage'),
    path('UPSparamterspage_api/<str:DeviceID>/', views.UPSparamterspage_api, name='UPSparamterspage_api'),


    path('device_details/', views.device_details, name='device_details'),
    path('device_details_api/', views.device_details_api, name='device_details_api'),

    path('download_images_view/<str:DeviceID>/', views.download_images_view, name='download_images_view'),


    path('testing_fw_upgrade/', views.fw_upload_testing, name='fw_upload_testing'),    

    path('firmware_upgrade/', views.firmware_upgrade_list, name='firmware_upgrade_list'),  
    path('firware_download/', views.firware_download, name='firware_download'),   

    path('download-hups-excel/<str:DeviceID>/', views.download_hups_excel_fast, name='download_hups_excel'), 
    path('download_rack_temp_excel_fast/<str:DeviceID>/', views.download_rack_temp_excel_fast, name='download_rack_temp_excel_fast'),  
    path('download_ambient_temp_excel/<str:DeviceID>/', views.download_ambient_temp_excel, name='download_ambient_temp_excel'),
    path('download_humi_sens_excel/<str:DeviceID>/', views.download_humi_sens_excel, name='download_humi_sens_excel'),
    path('download_smoke_sens_excel/<str:DeviceID>/', views.download_smoke_sens_excel, name='download_smoke_sens_excel'),  
    path('download_flood_sens_excel/<str:DeviceID>/', views.download_flood_sens_excel, name='download_flood_sens_excel'),  
    path('download_water_leak_excel/<str:DeviceID>/', views.download_water_leak_excel, name='download_water_leak_excel'),
    path('download_door_sens_excel/<str:DeviceID>/', views.download_door_sens_excel, name='download_door_sens_excel'),  
    path('download_door_block_excel/<str:DeviceID>/', views.download_door_block_excel, name='download_door_block_excel'),  

    
    
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)