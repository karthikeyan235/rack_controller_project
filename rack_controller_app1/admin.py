# from django.contrib import admin
# from .models import *
# # Register your models here.


# admin.site.register(LoginDetails)
# admin.site.register(ConnectivityTable)

# admin.site.register(AccessDetails)
# admin.site.register(UserToDeviceMapping)
# admin.site.register(SiteSettings)
# admin.site.register(SensorConfig)


# admin.site.register(UserLoginDetails)
# admin.site.register(RelayStatus)
# admin.site.register(DoorResetStatus)



# class SearchDeviceID(admin.ModelAdmin):
#     search_fields = ('DeviceID',)

# admin.site.register(LiveData,SearchDeviceID)


# admin.site.register(FirmwareUpgrade,SearchDeviceID)
# admin.site.register(FirmwareUpgradeLogs,SearchDeviceID)




####### admin site for developer only - rcadmin

from django.contrib import admin
from django.contrib.admin import AdminSite
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from .models import *  # Import your custom models

# ✅ Create a custom admin site that allows only "rcadmin" to log in
class MyAdminSite(AdminSite):
    # Title shown on the admin panel
    site_header = "Admin Panel"

    # Permission check to restrict admin access
    def has_permission(self, request):
        # Allow access only to active superuser with username 'rcadmin'
        return request.user.is_active and request.user.is_superuser and request.user.username == "rcadmin"

# ✅ Create an instance of your custom admin site
my_admin_site = MyAdminSite(name='myadmin')

# ✅ Register built-in Django auth models (Users and Groups)
my_admin_site.register(User, UserAdmin)     # Register User model with default admin config
my_admin_site.register(Group, GroupAdmin)   # Register Group model with default admin config

# ✅ Register your custom models
my_admin_site.register(LoginDetails)
my_admin_site.register(ConnectivityTable)
my_admin_site.register(AccessDetails)
my_admin_site.register(UserToDeviceMapping)
my_admin_site.register(SensorConfig)
my_admin_site.register(UserLoginDetails)

# ✅ Custom search admin for models using DeviceID field
class SearchDeviceID(admin.ModelAdmin):
    search_fields = ('DeviceID',)

# ✅ Register models with DeviceID search support
my_admin_site.register(SiteSettings, SearchDeviceID)
my_admin_site.register(LiveData, SearchDeviceID)
my_admin_site.register(FirmwareUpgrade, SearchDeviceID)
my_admin_site.register(FirmwareUpgradeLogs, SearchDeviceID)
my_admin_site.register(RelayStatus, SearchDeviceID)
my_admin_site.register(DoorResetStatus, SearchDeviceID)
my_admin_site.register(FanTemperatureSetting, SearchDeviceID)
my_admin_site.register(ControllerPowerOffLogs_ResponseFlag, SearchDeviceID)
my_admin_site.register(ControllerPowerOffLogs, SearchDeviceID)

# ✅ Custom search admin for ActiveAlarm (field is `device_id`)
class ActiveAlarmAdmin(admin.ModelAdmin):
    search_fields = ('device_id',)

# ✅ Register ActiveAlarm model
my_admin_site.register(ActiveAlarm, ActiveAlarmAdmin)

# ✅ Custom search admin for AcknowledgedAlarm (field is `alarm_id`)
class AcknowledgedAlarmAdmin(admin.ModelAdmin):
    search_fields = ('alarm_id',)

# ✅ Register AcknowledgedAlarm model
my_admin_site.register(AcknowledgedAlarm, AcknowledgedAlarmAdmin)
