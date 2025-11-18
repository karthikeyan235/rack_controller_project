from rest_framework import serializers                  # Importing DRF's serializers module
from rack_controller_app1.models import LiveData                            # Import the LiveData model

# Define a ModelSerializer for LiveData
# class LiveDataSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = LiveData                                # Telling serializer which model to use
#         fields = '__all__'                              # Include all model fields in the serialized output



class LiveDataSerializer(serializers.ModelSerializer):
    
    # Rename fields in the serialized output using `source`
    rack_temp = serializers.CharField(source='rack_temperature_sensor')          # renames rack_temperature_sensor → rack_temp
    ambient_temp = serializers.CharField(source='ambient_temperature_sensor')
    
    inv_serial_num = serializers.CharField(source='extracting_inv_serial_num_ascii')
    inv_status = serializers.IntegerField(source='extracting_inv_status_decimal')
    inv_ac_op_voltage = serializers.IntegerField(source='extracting_inv_ac_op_voltage_decimal')
    inv_current = serializers.IntegerField(source='extracting_current_decimal')
    inv_dc_ip_voltage = serializers.CharField(source='extracting_dc_ip_voltage_decimal')
    inv_temp = serializers.IntegerField(source='extracting_temp_decimal')
    Batterydata_battery_current = serializers.FloatField(source='Batterydata_battery_current_decimal_final')
    Batterydata_battery_voltage = serializers.FloatField(source='Batterydata_battery_voltage_decimal_final')
    Batterydata_Battery_soc = serializers.FloatField(source='Batterydata_Battery_soc_decimal_final')
    Batterydata_battery_soh = serializers.FloatField(source='Batterydata_battery_soh_decimal_final')
    Batterydata_cell_min_voltage = serializers.FloatField(source='Batterydata_cell_min_voltage_decimal_final')
    Batterydata_cell_max_volatge = serializers.FloatField(source='Batterydata_cell_max_volatge_decimal_final')
    Batterydata_cell_max_temp = serializers.FloatField(source='Batterydata_cell_max_temp_decimal_final')
    Batterydata_cycles_count = serializers.FloatField(source='Batterydata_cycles_count_decimal_final')
    Batterydata_Total_battery_capcity = serializers.FloatField(source='Batterydata_Total_battery_capcity_decimal_final')
    Rectifier1_Ac_input_voltage = serializers.CharField(source='Rectifier1_Ac_input_voltage_final')
    Rectifier1_Ac_input_Current = serializers.CharField(source='Rectifier1_Ac_input_Current_final')
    Rectifier1_AC_Frequency = serializers.CharField(source='Rectifier1_AC_Frequency_final')
    Rectifier1_Status = serializers.CharField(source='Rectifier1_Status_final')
    Rectifier1_DC_Output_Voltage = serializers.CharField(source='Rectifier1_DC_Output_Voltage_final')
    Rectifier1_DC_Output_Current = serializers.CharField(source='Rectifier1_DC_Output_Current_final')
    Rectifier1_Ambient_Temperature = serializers.CharField(source='Rectifier1_Ambient_Temperature_final')
    Rectifier1_Delta_Temperature = serializers.CharField(source='Rectifier1_Delta_Temperature_final')
    Rectifier1_HWGrpId_Ver_Rev = serializers.CharField(source='Rectifier1_HWGrpId_Ver_Rev_final')
    Rectifier1_Serial_num = serializers.CharField(source='Rectifier1_Serial_num_final')
    Rectifier2_Ac_input_voltage = serializers.CharField(source='Rectifier2_Ac_input_voltage_final')
    Rectifier2_Ac_input_Current = serializers.CharField(source='Rectifier2_Ac_input_Current_final')
    Rectifier2_AC_Frequency = serializers.CharField(source='Rectifier2_AC_Frequency_final')
    Rectifier2_Status = serializers.CharField(source='Rectifier2_Status_final')
    Rectifier2_DC_Output_Voltage = serializers.CharField(source='Rectifier2_DC_Output_Voltage_final')
    Rectifier2_DC_Output_Current = serializers.CharField(source='Rectifier2_DC_Output_Current_final')
    Rectifier2_Ambient_Temperature = serializers.CharField(source='Rectifier2_Ambient_Temperature_final')
    Rectifier2_Delta_Temperature = serializers.CharField(source='Rectifier2_Delta_Temperature_final')
    Rectifier2_HWGrpId_Ver_Rev = serializers.CharField(source='Rectifier2_HWGrpId_Ver_Rev_final')
    Rectifier2_Serial_num = serializers.CharField(source='Rectifier2_Serial_num_final')
    Battery_data_battery_bank_estimated_backup_time = serializers.FloatField(source='Battery_data_battery_bank_estimated_backup_time_final')
    Battery_data_module_remaining_ah = serializers.FloatField(source='Battery_data_module_remaining_ah_final')
    Battery_data_battery_status = serializers.CharField(source='Battery_data_battery_status_final')

    class Meta:
        model = LiveData
        # Use all required fields including renamed ones
        fields = [
            'DeviceID',
            'packet_datetime',
            'leakage_sensor',
            'rack_temp',                    
            'ambient_temp',                 
            'smoke_sensor',                 
            'ath_humidity_sensor',
            'Water_Leak_voltage',
            'Water_Leak_voltage_status',
            'ath_temperature_sensor',
            'door_sensor',
            'door_lock_sensor',
            'fan_relay_status',
            'fan_feedback',
            'relay_auxillary',
            'master_key_lock_open',
            'wrong_password_system_locked',
            'poweroff_accessed_userpwd',
            'Battery_data',
            'Inverter_data',
            'Solar_data',
            'Rectifier1_data',
            'Rectifier2_data',
            'Alaram_status',
            'Battery_estimated_data',
            'inv_serial_num',
            'inv_status',
            'inv_ac_op_voltage',
            'inv_current',
            'inv_dc_ip_voltage',
            'inv_temp',
            'Batterydata_battery_current',
            'Batterydata_battery_voltage',
            'Batterydata_Battery_soc',
            'Batterydata_battery_soh',
            'Batterydata_cell_min_voltage',
            'Batterydata_cell_max_volatge',
            'Batterydata_cell_max_temp',
            'Batterydata_cycles_count',
            'Batterydata_Total_battery_capcity',
            'Rectifier1_Ac_input_voltage',
            'Rectifier1_Ac_input_Current',
            'Rectifier1_AC_Frequency',
            'Rectifier1_Status',
            'Rectifier1_DC_Output_Voltage',
            'Rectifier1_DC_Output_Current',
            'Rectifier1_Ambient_Temperature',
            'Rectifier1_Delta_Temperature',
            'Rectifier1_HWGrpId_Ver_Rev',
            'Rectifier1_Serial_num',
            'Rectifier2_Ac_input_voltage',
            'Rectifier2_Ac_input_Current',
            'Rectifier2_AC_Frequency',
            'Rectifier2_Status',
            'Rectifier2_DC_Output_Voltage',
            'Rectifier2_DC_Output_Current',
            'Rectifier2_Ambient_Temperature',
            'Rectifier2_Delta_Temperature',
            'Rectifier2_HWGrpId_Ver_Rev',
            'Rectifier2_Serial_num',
            'Battery_data_battery_bank_estimated_backup_time',
            'Battery_data_module_remaining_ah',
            'Battery_data_battery_status',
            'solar_ip_voltage',
            'solar_ip_current',
            'solar_status',
            'solar_dc_op_voltage',
            'solar_dc_op_current',
            'solar_ambient_temp',
            'solar_delta_temp',
            'solar_HWGrpId_Ver_Rev',
            'solar_serial_num',
            
        ]