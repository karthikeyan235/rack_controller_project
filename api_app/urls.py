from django.urls import path
from . import views

urlpatterns = [
    path('all-devices-live-data/', views.get_live_data),
    path('live-data/<str:DeviceID>/', views.get_live_data_DeviceID),
    path('all-device-info/', views.get_all_device_info),
    path('all-device-live-alarms/', views.get_live_alarms),
    path('live-alarms/<str:DeviceID>/', views.get_live_alarms_DeviceID),
    path('get-active-alarms/', views.get_live_alarms_updated),

    path('historical-alarms/', views.AllDevicesAlarmGroupedAPIDatewise.as_view(), name='datewise-historical-alarms'),
    path('device-availability/', views.DeviceAvailabilityAPIView.as_view()),
    path('httppost/acknowledge-alarm/', views.acknowledge_alarm, name='acknowledge-alarm'),

    path('metrics-info/', views.metrics_info_api, name='metrics_info_api'),
    path('httppost/device_downtime/', views.device_downtime_or_maintainence, name='device_downtime_or_maintainence'),

    path('get_downtime_devices/', views.get_future_or_active_downtimes, name='get_future_or_active_downtimes'),



    # path('device-availability2/', views.DeviceAvailabilityAPIView2.as_view()),
]