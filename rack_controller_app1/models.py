from django.db import models
from django.utils import timezone


# Create your models here.


#=====================================================================


#tbl_login_details
class LoginDetails(models.Model):
    user_id = models.CharField(max_length=255)
    password = models.CharField(max_length=255)
    username = models.CharField(max_length=255)
    server_last_updated_datetime = models.DateTimeField(auto_now=True)
    user_photo_dir = models.CharField(max_length=255, default='')
    DeviceID = models.CharField(max_length=255, default='')
    

    def __str__(self):
        return self.user_id
    
    class Meta:
        db_table = 'tbl_login_details'

#=====================================================================


#tbl_connectivity_IP
class ConnectivityTable(models.Model):
    deviceid = models.IntegerField()
    ip_address = models.GenericIPAddressField()
    host_name = models.CharField(max_length=255)
    subnet_mask = models.GenericIPAddressField()
    default_gateway = models.GenericIPAddressField()

    def __str__(self):
        return f'DeviceID - {self.deviceid}'
    
    class Meta:
        db_table = 'tbl_connectivity_ip'


#=====================================================================


#tbl_live_data
class LiveData(models.Model):
    DeviceID = models.CharField(max_length=255, unique=True)
    packet_datetime = models.DateTimeField(null=True, blank=True)
    received_datetime = models.DateTimeField(null=True, blank=True)
    leakage_sensor = models.CharField(max_length=255)
    rack_temperature_sensor = models.CharField(max_length=255)
    ambient_temperature_sensor = models.CharField(max_length=255)
    smoke_sensor = models.CharField(max_length=255)
    ath_humidity_sensor = models.CharField(max_length=255)
    Water_Leak_voltage = models.CharField(max_length=255,default = '')
    Water_Leak_voltage_status = models.CharField(max_length=255,default = '')       #added
    ath_temperature_sensor = models.CharField(max_length=255)
    door_sensor = models.CharField(max_length=255)
    door_lock_sensor = models.CharField(max_length=255)
    fan_relay_status = models.CharField(max_length=255)
    fan_feedback = models.CharField(max_length=255)
    relay_auxillary = models.CharField(max_length=255)
    master_key_lock_open = models.CharField(max_length=255,default = '0')
    wrong_password_system_locked = models.CharField(max_length=255,default = '0')
    wrong_password_count = models.IntegerField(default = 0)


    low_battery_time = models.CharField(max_length=255,default = '0')
    input_voltage = models.CharField(max_length=255,default = '0')
    output_voltage = models.CharField(max_length=255,default = '0')

    system_voltage = models.CharField(max_length=255,default = '0')
    system_load = models.CharField(max_length=255,default = '0')

    MBD = models.CharField(max_length=255,default = '0')

    BatteryInstantCapacity = models.CharField(max_length=255,default = '0')
    SOC = models.CharField(max_length=255,default = '0')
    TotalBatteryCurrent = models.CharField(max_length=255,default = '0')

    NumberOfModulus = models.CharField(max_length=255,default = '0')

    ModulesCellVoltage = models.CharField(max_length=255,default = '0')

    ChargeOverCurrentL1 = models.CharField(max_length=255,default = '0')

    NumberOfSPVPanels = models.CharField(max_length=255,default = '0')
    RatingOfSPVPanels = models.CharField(max_length=255,default = '0')
    NumberOfPanelsConnected = models.CharField(max_length=255,default = '0')
    NumberOfFaultyPanels = models.CharField(max_length=255,default = '0')

    access_control_battery_soc = models.CharField(max_length=255,default = '')
    poweroff_accessed_userpwd = models.CharField(max_length=255,default = '')

    Battery_data = models.CharField(max_length=255,default = '')
    Inverter_data = models.CharField(max_length=255,default = '')
    Solar_data = models.CharField(max_length=255,default = '')
    Rectifier1_data = models.CharField(max_length=255,default = '')
    Rectifier2_data = models.CharField(max_length=255,default = '')
    Alaram_status = models.CharField(max_length=255,default = '')
    Battery_estimated_data = models.CharField(max_length=255,default = '')

    extracting_inv_serial_num_ascii = models.CharField(max_length=255,default = '')
    extracting_inv_status_decimal = models.IntegerField(default=0)
    extracting_inv_ac_op_voltage_decimal = models.IntegerField(default=0)
    extracting_current_decimal = models.IntegerField(default=0)
    extracting_dc_ip_voltage_decimal = models.FloatField(default=0.0)
    extracting_temp_decimal = models.IntegerField(default=0)
    extracting_software_ver_hex_ascii = models.CharField(max_length=25,default = '')

    Batterydata_battery_current_decimal_final = models.FloatField(default=0.0)
    Batterydata_battery_voltage_decimal_final = models.FloatField(default=0.0)
    Batterydata_Battery_soc_decimal_final = models.FloatField(default=0.0)
    Batterydata_battery_soh_decimal_final = models.FloatField(default=0.0)
    Batterydata_cell_min_voltage_decimal_final = models.FloatField(default=0.0)
    Batterydata_cell_max_volatge_decimal_final = models.FloatField(default=0.0)
    Batterydata_cell_max_temp_decimal_final = models.FloatField(default=0.0)
    Batterydata_cycles_count_decimal_final = models.FloatField(default=0.0)
    Batterydata_Total_battery_capcity_decimal_final = models.FloatField(default=0.0)
    Batterydata_serial_number_ascii_final = models.CharField(max_length=50,default = '')


    Rectifier1_Ac_input_voltage_final = models.CharField(max_length=25,default = '')
    Rectifier1_Ac_input_Current_final = models.CharField(max_length=25,default = '')
    Rectifier1_AC_Frequency_final = models.CharField(max_length=25,default = '')
    Rectifier1_Status_final = models.CharField(max_length=25,default = '')
    Rectifier1_DC_Output_Voltage_final = models.CharField(max_length=25,default = '')
    Rectifier1_DC_Output_Current_final = models.CharField(max_length=25,default = '')
    Rectifier1_Ambient_Temperature_final = models.CharField(max_length=25,default = '')
    Rectifier1_Delta_Temperature_final = models.CharField(max_length=25,default = '')
    Rectifier1_HWGrpId_Ver_Rev_final = models.CharField(max_length=100,default = '')
    Rectifier1_Serial_num_final = models.CharField(max_length=100,default = '')


    Rectifier2_Ac_input_voltage_final = models.CharField(max_length=25,default = '')
    Rectifier2_Ac_input_Current_final = models.CharField(max_length=25,default = '')
    Rectifier2_AC_Frequency_final = models.CharField(max_length=25,default = '')
    Rectifier2_Status_final = models.CharField(max_length=25,default = '')
    Rectifier2_DC_Output_Voltage_final = models.CharField(max_length=25,default = '')
    Rectifier2_DC_Output_Current_final = models.CharField(max_length=25,default = '')
    Rectifier2_Ambient_Temperature_final = models.CharField(max_length=25,default = '')
    Rectifier2_Delta_Temperature_final = models.CharField(max_length=25,default = '')
    Rectifier2_HWGrpId_Ver_Rev_final = models.CharField(max_length=100,default = '')
    Rectifier2_Serial_num_final = models.CharField(max_length=100,default = '')

    Battery_data_battery_bank_estimated_backup_time_final = models.FloatField(default=0.0)
    Battery_data_module_remaining_ah_final = models.FloatField(default=0.0)
    Battery_data_battery_status_final = models.CharField(max_length=10,default = '')

    solar_ip_voltage  = models.FloatField(default=0.0)
    solar_ip_current  = models.FloatField(default=0.0)
    solar_status  = models.FloatField(default=0.0)
    solar_dc_op_voltage  = models.FloatField(default=0.0)
    solar_dc_op_current  = models.FloatField(default=0.0)
    solar_ambient_temp  = models.FloatField(default=0.0)
    solar_delta_temp  = models.FloatField(default=0.0)
    solar_HWGrpId_Ver_Rev= models.CharField(max_length=25,default = '')
    solar_serial_num = models.CharField(max_length=25,default = '')

    fan_temp1_setting = models.FloatField(default=25.0)
    fan_temp2_setting = models.FloatField(default=35.0)
    fan_temp3_setting = models.FloatField(default=60.0)


    fw_upgrade_controller = models.BooleanField(default=False)
    fw_upgrade_hups = models.BooleanField(default=False)
    fw_upgrade_processor = models.BooleanField(default=False)

    ip_address = models.CharField(max_length=50,default = '')
    subnet = models.CharField(max_length=50,default = '')
    default_gateway = models.CharField(max_length=50,default = '')

    
    def __str__(self):
        return f'DeviceID - {self.DeviceID}'
    
    class Meta:
        db_table = 'tbl_live_data'


#=====================================================================


#tbl_live_data
class AccessDetails(models.Model):
    user_id = models.CharField(max_length=255)
    DeviceID = models.CharField(max_length=255,default = '')
    password = models.CharField(max_length=255)
    login_datetime = models.DateTimeField(null=True, blank=True)
    logout_datetime = models.DateTimeField(null=True, blank=True)
    photo_folder_dir = models.CharField(max_length=255)

    def __str__(self):
        return f'userid - {self.user_id}, DeviceID - {self.DeviceID}'
    
    class Meta:
        db_table = 'tbl_access_details'
        


#=====================================================================


#tbl_user_Device_mapping
class UserToDeviceMapping(models.Model):
    username = models.CharField(max_length=255,default='')
    DeviceID = models.CharField(max_length=255,default='')

    def __str__(self):
        return f'userid - {self.username}, DeviceID - {self.DeviceID}'
    
    class Meta:
        db_table = 'tbl_user_device_mapping'


#=====================================================================


class SiteSettings(models.Model):
    id = models.AutoField(primary_key=True)
    DeviceID = models.CharField(max_length=255)
    SiteName = models.CharField(max_length=255,default = 'SiteName')
    Latitude = models.CharField(max_length=255,default = '00.000')
    Longitude = models.CharField(max_length=255,default = '00.000')
    host_name = models.CharField(max_length=255,default = 'HostName')
    Ip_addr = models.CharField(max_length=255,default = '0.0.0.0')
    Subnet = models.CharField(max_length=255,default = '0.0.0.0')
    Default_gateway = models.CharField(max_length=255,default = '0.0.0.0')
    Timezone = models.CharField(max_length=255, default='UTC')

    def __str__(self):
        return self.DeviceID
    
    class Meta:
        db_table = 'tbl_device_sitesettings'

        
#=====================================================================


class SensorConfig(models.Model):
    id = models.AutoField(primary_key=True)
    DeviceID = models.CharField(max_length=255, default='')

    leakage_sensor = models.BooleanField(default=False)

    rack_temperature_sensor = models.BooleanField(default=False)
    rack_temperature_sensor_high_threshold = models.CharField(max_length=255, default='65.0')
    rack_temperature_sensor_low_threshold = models.CharField(max_length=255, default='15.0')
    rack_temperature_sensor_hystersis = models.CharField(max_length=255, default='0.0')

    ambient_temperature_sensor = models.BooleanField(default=False)
    ambient_temperature_sensor_high_threshold = models.CharField(max_length=255, default='65.0')
    ambient_temperature_sensor_low_threshold = models.CharField(max_length=255, default='15.0')
    ambient_temperature_sensor_hystersis = models.CharField(max_length=255, default='0.0')

    smoke_sensor = models.BooleanField(default=False)

    ath_humidity_sensor = models.BooleanField(default=False)
    ath_humidity_sensor_high_threshold = models.CharField(max_length=255, default='90.0')
    ath_humidity_sensor_low_threshold = models.CharField(max_length=255, default='0.0')
    ath_humidity_sensor_hystersis = models.CharField(max_length=255, default='0.0')

    ath_temperature_sensor = models.BooleanField(default=False)
    ath_temperature_sensor_high_threshold = models.CharField(max_length=255, default='65.0')
    ath_temperature_sensor_low_threshold = models.CharField(max_length=255, default='15.0')
    ath_temperature_sensor_hystersis = models.CharField(max_length=255, default='0.0')

    door_sensor = models.BooleanField(default=False)
    door_lock_sensor = models.BooleanField(default=False)
    fan_relay_status = models.BooleanField(default=False)
    fan_feedback = models.BooleanField(default=False)
    relay_auxillary = models.BooleanField(default=False)

    def __str__(self):
        return self.DeviceID
    
    class Meta:
        db_table = 'tbl_sensorconfig'



#=======================================================================================================


class RelayStatus(models.Model):
    id = models.AutoField(primary_key=True)
    DeviceID = models.CharField(max_length=255, default='')
    relay1_status = models.CharField(max_length=1, default='0')
    relay2_status = models.CharField(max_length=1, default='0')
    Door_unlocking_from_ui = models.CharField(max_length=1, default='0')
    user_action = models.CharField(max_length=1, default='0')

    def __str__(self):
        return self.DeviceID

    class Meta:
        db_table = 'tbl_relaystatus'


#=======================================================================================================


class DoorResetStatus(models.Model):
    id = models.AutoField(primary_key=True)
    DeviceID = models.CharField(max_length=255, default='')
    DoorResetStatus = models.CharField(max_length=1, default='0')

    def __str__(self):
        return self.DeviceID

    class Meta:
        db_table = 'tbl_doorresetstatus'


#=======================================================================================================


#tbl_user_login_details
class UserLoginDetails(models.Model):
    username = models.CharField(max_length=255)
    password = models.CharField(max_length=255)
    server_last_updated_datetime = models.DateTimeField(auto_now_add=True)
    user_photo_dir = models.CharField(max_length=255, default='')

    def __str__(self):
        return self.username
    
    class Meta:
        db_table = 'tbl_user_login_details'


#=======================================================================================================


class ControllerPowerOffLogs(models.Model):
    DeviceID = models.CharField(max_length=25,default='')
    poweroff_datetime = models.DateTimeField()
    poweron_datetime = models.DateTimeField()
    user = models.CharField(max_length=255)
    pwd = models.CharField(max_length=255)

    class Meta:
        db_table= 'tbl_controllerpowerofflogs'

    def __str__(self):
        return f"DeviceID - {self.DeviceID},poweroff_datetime - {self.poweroff_datetime},poweron_datetime - {self.poweron_datetime},user - {self.user},pwd - {self.pwd}\n"


#=======================================================================================================


class ControllerPowerOffLogs_ResponseFlag(models.Model):
    DeviceID = models.CharField(max_length = 10)
    ResponseFlag = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.DeviceID}'

    class Meta:
        db_table = 'tbl_controllerpowerofflogs_responseflag'


#=======================================================================================================


#tbl_FanTemperatureSetting
class FanTemperatureSetting(models.Model):
    DeviceID = models.CharField(max_length = 10)
    Temperature_1 = models.FloatField(default=25.0)
    Temperature_2 = models.FloatField(default=35.0)
    Temperature_3 = models.FloatField(default=60.0)

    def __str__(self):
        return f'{self.DeviceID}'

    class Meta:
        db_table = 'tbl_fantemperaturesetting'


#=======================================================================================================


#tbl_firmware_upgrade_schedule
class FirmwareUpgrade(models.Model):
    DeviceID = models.CharField(max_length = 10)

    fw_upgrade_processor = models.DateTimeField(auto_now_add=True)
    fw_processor_bit = models.BooleanField(default=False)

    fw_upgrade_controller = models.DateTimeField(auto_now_add=True)
    fw_controller_bit = models.BooleanField(default=False)

    fw_upgrade_hups = models.DateTimeField(auto_now_add=True)
    fw_hups_bit = models.BooleanField(default=False)

    def __str__(self):
        return f'DeviceID - {self.DeviceID}'

    class Meta:
        db_table = 'tbl_firmware_upgrade_schedule'


#=======================================================================================================


#tbl_photoname_changed
class PhotonameChangedLogs(models.Model):
    DeviceID = models.CharField(max_length = 10)

    servertime = models.CharField(max_length = 50)
    rasberytime = models.CharField(max_length = 50)

    def __str__(self):
        return f'DeviceID - {self.DeviceID}'

    class Meta:
        db_table = 'tbl_photoname_changed'

#=======================================================================================================


class AcknowledgedAlarm(models.Model):
    alarm_id = models.CharField(max_length=255, unique=True)  # Store unique alarm ID
    acknowledged_at = models.DateTimeField(auto_now_add=True)  # Timestamp of acknowledgment

    def __str__(self):
        return self.alarm_id
    
    class Meta:
        db_table = 'tbl_acknowledgedalarm'
    

#=======================================================================================================


import uuid

class ActiveAlarm(models.Model):
    uuid_key = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    device_id = models.CharField(max_length=100)
    alarm_type = models.CharField(max_length=100)
    alarm_code = models.CharField(max_length=100)
    triggered_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)  # True if alarm is resolved

    resolved_at = models.DateTimeField(null=True, blank=True)  # Timestamp of resolution
    
    class Meta:
        indexes = [
        models.Index(fields=['device_id', 'alarm_type', 'alarm_code']),
        ]
        db_table = 'tbl_activealarmid'

    def __str__(self):
        return str(self.uuid_key)


#=======================================================================================================


class FirmwareUpgradeLogs(models.Model):
    DeviceID = models.CharField(max_length=10)
    file_type = models.CharField(max_length=15)  # 'controller' or 'processor'
    file_name = models.CharField(max_length=255)
    upload_time = models.DateTimeField()
    completion_time = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.DeviceID} | file_type-{self.file_type} | upload_time-{self.upload_time} | completion_time-{self.completion_time}'
    
    class Meta:
        db_table = 'tbl_firmware_upgrade_logs'


#=======================================================================================================


class DeviceMaintainenceRecords(models.Model):
    DeviceID = models.CharField(max_length=10)
    dt_start_utc = models.DateTimeField()
    dt_end_utc = models.DateTimeField()
    downtime_start = models.DateTimeField()
    downtime_end = models.DateTimeField()
    reason = models.CharField(max_length=100)
    initiated_by = models.CharField(max_length=100)

    def __str__(self):
        return self.DeviceID
    
    class Meta:
        db_table = 'tbl_device_maintainence_records'


#=======================================================================================================


class DeviceMaintainenceLive(models.Model):
    DeviceID = models.CharField(max_length=10)
    dt_start_utc = models.DateTimeField()
    dt_end_utc = models.DateTimeField()
    downtime_start = models.DateTimeField()
    downtime_end = models.DateTimeField()
    reason = models.CharField(max_length=100)
    initiated_by = models.CharField(max_length=100)
    status = models.CharField(
    max_length=20,
    choices=[("scheduled", "Scheduled"), ("completed", "Completed")],
    default="scheduled"
    )

    def __str__(self):
        return self.DeviceID
    
    class Meta:
        db_table = 'tbl_device_maintainence_live'


#=======================================================================================================



