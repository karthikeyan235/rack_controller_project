from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from django.contrib import messages
from .models import *
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse,HttpResponse
import json
from datetime import datetime
from django.utils import timezone
import logging
from django.db import connection
from .utils import *
import os
from django.conf import settings
from .forms import *
from datetime import timedelta
from django.utils.timezone import make_aware
import re
from django.core.paginator import Paginator
import zipfile
from PIL import Image
from io import BytesIO
from django.http import StreamingHttpResponse
from zipstream import ZipFile  # pip install zipstream-new

import xlsxwriter  #pip install XlsxWriter
from io import BytesIO
from django.http import HttpResponse
from django.db import connection
from django.contrib.auth.decorators import login_required


# Create a reusable function to get a device-specific logger
def get_device_logger(device_id):
    """
    This function returns a custom logger object for a given device ID.
    Each logger writes logs to a separate file named 'device_<device_id>.log'.
    """

    # Create a custom logger name per device
    logger_name = f"device_logger_{device_id}"
    
    # Check if this logger already exists in memory to avoid duplicate handlers
    if logger_name in logging.Logger.manager.loggerDict:
        return logging.getLogger(logger_name)

    # Create the logger
    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.ERROR)  # You can adjust the level here

    # Create logs directory if not exists
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)

    # Set the log file path per device
    log_file = os.path.join(log_dir, f"device_{device_id}.log")

    # Create a file handler for this device
    handler = logging.FileHandler(log_file, mode='a')  # 'a' for append mode

    # Define log format
    formatter = logging.Formatter('\n\n%(asctime)s [%(levelname)s] %(message)s')
    handler.setFormatter(formatter)

    # Add the handler to the logger
    logger.addHandler(handler)

    # Avoid propagating logs to the root logger
    logger.propagate = False

    return logger


#=====================================================================================


logging.basicConfig(
    level=logging.ERROR,
    format='\n\n%(asctime)s [%(levelname)s] %(message)s',
    filename='logs/error_BadReq_image.log',
    filemode='a'
)


#=====================================================================================


@csrf_exempt
def rc_json_data(request):
    
    try:
        if request.method == 'POST':
                
            json_data = json.loads(request.body)

            # try:
            #     logging.error(f"json:- {json_data}")
            # except:
            #     pass


            ### LIVE DATA ###
            DeviceID = json_data.get('LiveData', {}).get('deviceid', '')

            device_logger = get_device_logger(DeviceID)

            # Log the received JSON using the device-specific logger
            device_logger.error(f"Received JSON: {json_data}")


            # Extract datetime from the JSON payload
            datetime_str = json_data.get('LiveData', {}).get('datetime', '')
            
            # Check if datetime_str has a value
            if datetime_str:
                try:
                    # Try parsing with format: 'YYYY-MM-DD HH:MM:SS'
                    datetime_value = datetime.strptime(datetime_str, '%Y-%m-%d %H:%M:%S')
                except ValueError:
                    try:
                        # If first format fails, try parsing with format: 'DD-MM-YY HH:MM:SS'
                        datetime_value = datetime.strptime(datetime_str, '%d-%m-%y %H:%M:%S')
                    except ValueError:
                        # If both formats fail, fallback to current time
                        datetime_value = timezone.now()
            else:
                # If datetime_str is None or empty, use the current time
                datetime_value = timezone.now()

            # Remove microseconds from datetime to ensure it is saved as 'YYYY-MM-DD HH:MM:SS'
            datetime_value = datetime_value.replace(microsecond=0)
            

            # Extract sensor values
            leakage_sens = json_data.get('LiveData', {}).get('leakage_sensor', '')
            rack_temp_sens = json_data.get('LiveData', {}).get('rack_temperature_sensor', '0')
            ambient_temp_sens = json_data.get('LiveData', {}).get('ambient_temperature_sensor', '0')
            smoke_sens = json_data.get('LiveData', {}).get('smoke_sensor', '')
            ath_humi_sens = json_data.get('LiveData', {}).get('ath_humidity_sensor', '0')
            Water_Leak_voltage = json_data.get('LiveData', {}).get('Water_Leak_voltage', '')
            ath_temp_sens = json_data.get('LiveData', {}).get('ath_temperature_sensor', '')
            door_sensor = json_data.get('LiveData', {}).get('door_sensor', '')
            door_lock_sensor = json_data.get('LiveData', {}).get('door_lock_sensor', '')
            fan_relay_status = json_data.get('LiveData', {}).get('fan_relay_status', '')
            fan_feedback = json_data.get('LiveData', {}).get('fan_feedback', '')
            relay_auxillary = json_data.get('LiveData', {}).get('relay_auxillary', '')
            master_key_lock_open = json_data.get('LiveData', {}).get('master_key_lock_open', '')
            wrong_password_system_locked = json_data.get('LiveData', {}).get('wrong_password_system_locked', '')
            wrong_password_count = json_data.get('LiveData', {}).get('wrong_password_count', 0)

            fan_temp_set = json_data.get('LiveData', {}).get('fan_temp_set', '')

            fw_upgrade_controller = json_data.get('LiveData', {}).get('fw_upgrade_controller', False)
            fw_upgrade_hups = json_data.get('LiveData', {}).get('fw_upgrade_hups', False)
            fw_upgrade_processor = json_data.get('LiveData', {}).get('fw_upgrade_processor', False)

            if fan_temp_set:
                fan_temp_set_list = fan_temp_set.split(',')
                fan_temp1_setting = float(fan_temp_set_list[0])
                fan_temp2_setting = float(fan_temp_set_list[1])
                fan_temp3_setting = float(fan_temp_set_list[2])
            else:
                fan_temp1_setting = 25.0
                fan_temp2_setting = 35.0
                fan_temp3_setting = 60.0


            device_live_relay_status = fan_relay_status[3:5]

            ip_address = json_data.get('LiveData', {}).get('ip_address', '')
            subnet = json_data.get('LiveData', {}).get('subnet', '')
            default_gateway = json_data.get('LiveData', {}).get('default_gateway', '')



            ### UpsParam
            ups_param = json_data.get('UpsParam', {})
            # Assign values with a fallback to '0' if the key is missing, and truncate to 25 characters
            low_battery_time = ups_param.get('low_battery_time', '0')[:25]
            input_voltage = ups_param.get('input_voltage', '0')[:25]
            output_voltage = ups_param.get('output_voltage', '0')[:25]


            ### DCPP_monitoring
            DCPP_monitoring = json_data.get('DCPP_monitoring', {})
            # Assign values with a fallback to '0' if the key is missing, and truncate to 25 characters
            system_voltage = DCPP_monitoring.get('system_voltage', '0')[:25]
            system_load = DCPP_monitoring.get('system_load', '0')[:25]


            ### DCPP_urgent
            DCPP_urgent = json_data.get('DCPP_urgent', {})
            # Assign values with a fallback to '0' if the key is missing, and truncate to 25 characters
            MBD = DCPP_urgent.get('MBD', '0')[:25]


            ### Lithium_monitoring
            Lithium_monitoring = json_data.get('Lithium_monitoring', {})
            # Assign values with a fallback to '0' if the key is missing, and truncate to 25 characters
            BatteryInstantCapacity = Lithium_monitoring.get('BatteryInstantCapacity', '0')[:25]
            SOC = Lithium_monitoring.get('SOC', '0')[:25]
            TotalBatteryCurrent = Lithium_monitoring.get('TotalBatteryCurrent', '0')[:25]


            ### LithiumSysDetails
            LithiumSysDetails = json_data.get('LithiumSysDetails', {})
            # Assign values with a fallback to '0' if the key is missing, and truncate to 25 characters
            NumberOfModulus = LithiumSysDetails.get('NumberOfModulus', '0')[:25]


            ### Lithium_urgent
            Lithium_urgent = json_data.get('Lithium_urgent', {})
            # Assign values with a fallback to '0' if the key is missing, and truncate to 25 characters
            ModulesCellVoltage = Lithium_urgent.get('ModulesCellVoltage', '0')[:25]
            

            ### Lithium_non_urgent
            Lithium_non_urgent = json_data.get('Lithium_non_urgent', {})
            # Assign values with a fallback to '0' if the key is missing, and truncate to 25 characters
            ChargeOverCurrentL1 = Lithium_non_urgent.get('ChargeOverCurrentL1', '0')[:25]


            ### SPVSysDetails
            SPVSysDetails = json_data.get('SPVSysDetails', {})
            # Assign values with a fallback to '0' if the key is missing, and truncate to 25 characters
            NumberOfSPVPanels = SPVSysDetails.get('NumberOfSPVPanels', '0')[:25]
            RatingOfSPVPanels = SPVSysDetails.get('RatingOfSPVPanels', '0')[:25]
            NumberOfPanelsConnected = SPVSysDetails.get('NumberOfPanelsConnected', '0')[:25]
            NumberOfFaultyPanels = SPVSysDetails.get('NumberOfFaultyPanels', '0')[:25]


            access_control_battery_soc = json_data.get('LiveData', {}).get('access_control_battery_soc', '')
            poweroff_accessed_userpwd = json_data.get('LiveData', {}).get('poweroff_accessed_userpwd', '')

            Battery_data = ups_param.get('Battery_data', '0')[:150]
            Inverter_data = ups_param.get('Inverter_data', '0')[:150]
            Solar_data = ups_param.get('Solar_data', '0')[:150]
            Rectifier1_data = ups_param.get('Rectifier1_data', '0')[:150]
            Rectifier2_data = ups_param.get('Rectifier2_data', '0')[:150]
            Alaram_status = ups_param.get('Alaram_status', '0')[:150]
            Battery_estimated_data = ups_param.get('Battery_estimated_data', '0')[:150]


            extracting_inv_serial_num_hex = Inverter_data[6:38]
            extracting_inv_status_hex = Inverter_data[38:42]
            extracting_inv_ac_op_voltage_hex = Inverter_data[42:46]
            extracting_current_hex = Inverter_data[46:50]
            extracting_dc_ip_voltage_hex = Inverter_data[50:54]
            extracting_temp_hex = Inverter_data[54:58]
            extracting_software_ver_hex = Inverter_data[78:86]


            if extracting_inv_serial_num_hex:
                extracting_inv_serial_num_ascii = hex_to_ascii(extracting_inv_serial_num_hex)
            else:
                extracting_inv_serial_num_ascii = ''
            
            if extracting_inv_status_hex:
                extracting_inv_status_decimal = hex_to_decimal(extracting_inv_status_hex)
            else:
                extracting_inv_status_decimal = 0

            if extracting_inv_ac_op_voltage_hex:
                extracting_inv_ac_op_voltage_decimal = hex_to_decimal(extracting_inv_ac_op_voltage_hex)
            else:
                extracting_inv_ac_op_voltage_decimal = 0

            if  extracting_current_hex:
                extracting_current_decimal = (hex_to_decimal(extracting_current_hex)) / 10
            else:
                extracting_current_decimal = 0

            if extracting_dc_ip_voltage_hex:
                extracting_dc_ip_voltage_decimal = hex_to_decimal(extracting_dc_ip_voltage_hex) / 10
            else:
                extracting_dc_ip_voltage_decimal = 0.0

            if extracting_temp_hex:
                extracting_temp_decimal = hex_to_decimal(extracting_temp_hex)
            else:
                extracting_temp_decimal = 0

            if extracting_software_ver_hex:
                extracting_software_ver_hex_ascii = hex_to_ascii(extracting_software_ver_hex)
            else:
                extracting_software_ver_hex_ascii = ''

            
        
            if Battery_data:

                Batterydata_battery_current =Battery_data[6:10]
                Batterydata_battery_voltage = Battery_data[10:14]
                Batterydata_Battery_soc = Battery_data[14:18]
                Batterydata_battery_soh = Battery_data[18:22]
                Batterydata_cell_min_voltage  = Battery_data[22:26]
                Batterydata_cell_max_volatge = Battery_data[26:30]
                Batterydata_cell_max_temp = Battery_data[46:50]
                Batterydata_cycles_count = Battery_data[50:54]
                Batterydata_Total_battery_capcity = Battery_data[54:58]
                Batterydata_serial_number = Battery_data[58:106]

                Batterydata_battery_current_decimal = hex_to_decimal(Batterydata_battery_current)
                Batterydata_battery_voltage_decimal = hex_to_decimal(Batterydata_battery_voltage)
                Batterydata_Battery_soc_decimal = hex_to_decimal(Batterydata_Battery_soc)
                Batterydata_battery_soh_decimal = hex_to_decimal(Batterydata_battery_soh)
                Batterydata_cell_min_voltage_decimal = hex_to_decimal(Batterydata_cell_min_voltage)
                Batterydata_cell_max_volatge_decimal = hex_to_decimal(Batterydata_cell_max_volatge)
                Batterydata_cell_max_temp_decimal = hex_to_decimal(Batterydata_cell_max_temp)
                Batterydata_cycles_count_decimal = hex_to_decimal(Batterydata_cycles_count)
                Batterydata_Total_battery_capcity_decimal = hex_to_decimal(Batterydata_Total_battery_capcity)
                Batterydata_serial_number_ascii = hex_to_ascii(Batterydata_serial_number)


                if Batterydata_battery_current_decimal >= 0x8000:
                    Batterydata_battery_current_decimal_final = (Batterydata_battery_current_decimal - 0x10000)/10 
                else:
                    Batterydata_battery_current_decimal_final = Batterydata_battery_current_decimal/10

                    
                Batterydata_battery_voltage_decimal_final = Batterydata_battery_voltage_decimal/10
                Batterydata_Battery_soc_decimal_final = Batterydata_Battery_soc_decimal/10
                Batterydata_battery_soh_decimal_final = Batterydata_battery_soh_decimal/10
                Batterydata_cell_min_voltage_decimal_final = Batterydata_cell_min_voltage_decimal/1000
                Batterydata_cell_max_volatge_decimal_final = Batterydata_cell_max_volatge_decimal/1000
                Batterydata_cell_max_temp_decimal_final = Batterydata_cell_max_temp_decimal
                Batterydata_cycles_count_decimal_final = Batterydata_cycles_count_decimal
                Batterydata_Total_battery_capcity_decimal_final = Batterydata_Total_battery_capcity_decimal
                Batterydata_serial_number_ascii_final = Batterydata_serial_number_ascii
            else:
                Batterydata_battery_current_decimal_final = 0.0
                Batterydata_battery_voltage_decimal_final = 0.0
                Batterydata_Battery_soc_decimal_final = 0.0
                Batterydata_battery_soh_decimal_final = 0.0
                Batterydata_cell_min_voltage_decimal_final = 0.0
                Batterydata_cell_max_volatge_decimal_final = 0.0
                Batterydata_cell_max_temp_decimal_final = 0.0
                Batterydata_cycles_count_decimal_final = 0.0
                Batterydata_Total_battery_capcity_decimal_final = 0.0
                Batterydata_serial_number_ascii_final = ''


            if Rectifier1_data:

                Rectifier1_Ac_input_voltage = Rectifier1_data[6:10]
                Rectifier1_Ac_input_Current = Rectifier1_data[10:14]
                Rectifier1_AC_Frequency = Rectifier1_data[14:18]
                Rectifier1_Status = Rectifier1_data[18:22]
                Rectifier1_DC_Output_Voltage = Rectifier1_data[22:26]
                Rectifier1_DC_Output_Current = Rectifier1_data[26:30]
                Rectifier1_Ambient_Temperature = Rectifier1_data[30:34]
                Rectifier1_Delta_Temperature = Rectifier1_data[34:38]
                Rectifier1_HWGrpId_Ver_Rev = Rectifier1_data[38:86]
                Rectifier1_Serial_num = Rectifier1_data[86:118]

                Rectifier1_Ac_input_voltage_conv = hex_to_decimal(Rectifier1_Ac_input_voltage)
                Rectifier1_Ac_input_Current_conv = hex_to_decimal(Rectifier1_Ac_input_Current)
                Rectifier1_AC_Frequency_conv = hex_to_decimal(Rectifier1_AC_Frequency)
                Rectifier1_Status_conv = hex_to_decimal(Rectifier1_Status)
                Rectifier1_DC_Output_Voltage_conv = hex_to_decimal(Rectifier1_DC_Output_Voltage)
                Rectifier1_DC_Output_Current_conv = hex_to_decimal(Rectifier1_DC_Output_Current)
                Rectifier1_Ambient_Temperature_conv = hex_to_decimal(Rectifier1_Ambient_Temperature)
                Rectifier1_Delta_Temperature_conv = hex_to_decimal(Rectifier1_Delta_Temperature)
                Rectifier1_HWGrpId_Ver_Rev_conv =  hex_to_ascii(Rectifier1_HWGrpId_Ver_Rev)
                Rectifier1_Serial_num_conv =  hex_to_ascii(Rectifier1_Serial_num)


                Rectifier1_Ac_input_voltage_final = Rectifier1_Ac_input_voltage_conv
                Rectifier1_Ac_input_Current_final = Rectifier1_Ac_input_Current_conv/10
                Rectifier1_AC_Frequency_final = Rectifier1_AC_Frequency_conv/10
                Rectifier1_Status_final = Rectifier1_Status_conv
                Rectifier1_DC_Output_Voltage_final = Rectifier1_DC_Output_Voltage_conv/10
                Rectifier1_DC_Output_Current_final = Rectifier1_DC_Output_Current_conv/10
                Rectifier1_Ambient_Temperature_final = Rectifier1_Ambient_Temperature_conv/10
                Rectifier1_Delta_Temperature_final = Rectifier1_Delta_Temperature_conv/10
                Rectifier1_HWGrpId_Ver_Rev_final = Rectifier1_HWGrpId_Ver_Rev_conv
                Rectifier1_Serial_num_final = Rectifier1_Serial_num_conv
                
            else:
                Rectifier1_Ac_input_voltage_final = '0'
                Rectifier1_Ac_input_Current_final = '0'
                Rectifier1_AC_Frequency_final = '0'
                Rectifier1_Status_final = '0'
                Rectifier1_DC_Output_Voltage_final = '0'
                Rectifier1_DC_Output_Current_final = '0'
                Rectifier1_Ambient_Temperature_final = '0'
                Rectifier1_Delta_Temperature_final = '0'
                Rectifier1_HWGrpId_Ver_Rev_final = '0'
                Rectifier1_Serial_num_final = '0'


            if Rectifier2_data:

                Rectifier2_Ac_input_voltage = Rectifier2_data[6:10]
                Rectifier2_Ac_input_Current = Rectifier2_data[10:14]
                Rectifier2_AC_Frequency = Rectifier2_data[14:18]
                Rectifier2_Status = Rectifier2_data[18:22]
                Rectifier2_DC_Output_Voltage = Rectifier2_data[22:26]
                Rectifier2_DC_Output_Current = Rectifier2_data[26:30]
                Rectifier2_Ambient_Temperature = Rectifier2_data[30:34]
                Rectifier2_Delta_Temperature = Rectifier2_data[34:38]
                Rectifier2_HWGrpId_Ver_Rev = Rectifier2_data[38:86]
                Rectifier2_Serial_num = Rectifier2_data[86:118]

                Rectifier2_Ac_input_voltage_conv = hex_to_decimal(Rectifier2_Ac_input_voltage)
                Rectifier2_Ac_input_Current_conv = hex_to_decimal(Rectifier2_Ac_input_Current)
                Rectifier2_AC_Frequency_conv = hex_to_decimal(Rectifier2_AC_Frequency)
                Rectifier2_Status_conv = hex_to_decimal(Rectifier2_Status)
                Rectifier2_DC_Output_Voltage_conv = hex_to_decimal(Rectifier2_DC_Output_Voltage)
                Rectifier2_DC_Output_Current_conv = hex_to_decimal(Rectifier2_DC_Output_Current)
                Rectifier2_Ambient_Temperature_conv = hex_to_decimal(Rectifier2_Ambient_Temperature)
                Rectifier2_Delta_Temperature_conv = hex_to_decimal(Rectifier2_Delta_Temperature)
                Rectifier2_HWGrpId_Ver_Rev_conv =  hex_to_ascii(Rectifier2_HWGrpId_Ver_Rev)
                Rectifier2_Serial_num_conv =  hex_to_ascii(Rectifier2_Serial_num)


                Rectifier2_Ac_input_voltage_final = Rectifier2_Ac_input_voltage_conv
                Rectifier2_Ac_input_Current_final = Rectifier2_Ac_input_Current_conv/10
                Rectifier2_AC_Frequency_final = Rectifier2_AC_Frequency_conv/10
                Rectifier2_Status_final = Rectifier2_Status_conv
                Rectifier2_DC_Output_Voltage_final = Rectifier2_DC_Output_Voltage_conv/10
                Rectifier2_DC_Output_Current_final = Rectifier2_DC_Output_Current_conv/10
                Rectifier2_Ambient_Temperature_final = Rectifier2_Ambient_Temperature_conv/10
                Rectifier2_Delta_Temperature_final = Rectifier2_Delta_Temperature_conv/10
                Rectifier2_HWGrpId_Ver_Rev_final = Rectifier2_HWGrpId_Ver_Rev_conv
                Rectifier2_Serial_num_final = Rectifier2_Serial_num_conv
                
            else:
                Rectifier2_Ac_input_voltage_final = '0'
                Rectifier2_Ac_input_Current_final = '0'
                Rectifier2_AC_Frequency_final = '0'
                Rectifier2_Status_final = '0'
                Rectifier2_DC_Output_Voltage_final = '0'
                Rectifier2_DC_Output_Current_final = '0'
                Rectifier2_Ambient_Temperature_final = '0'
                Rectifier2_Delta_Temperature_final = '0'
                Rectifier2_HWGrpId_Ver_Rev_final = '0'
                Rectifier2_Serial_num_final = '0'


            if Battery_estimated_data:
                Battery_data_battery_bank_estimated_backup_time = Battery_estimated_data[6:10]
                Battery_data_module_remaining_ah = Battery_estimated_data[18:22]
                Battery_data_battery_status = Battery_estimated_data[42:46]

                Battery_data_battery_bank_estimated_backup_time_conv = hex_to_decimal(Battery_data_battery_bank_estimated_backup_time)
                Battery_data_module_remaining_ah_conv = hex_to_decimal(Battery_data_module_remaining_ah)
                Battery_data_battery_status_conv = hex_to_decimal(Battery_data_battery_status)

    
                Battery_data_battery_bank_estimated_backup_time_final = Battery_data_battery_bank_estimated_backup_time_conv
                Battery_data_module_remaining_ah_final = Battery_data_module_remaining_ah_conv/100
                Battery_data_battery_status_final = Battery_data_battery_status_conv

            else:
                Battery_data_battery_bank_estimated_backup_time_final = 0.0
                Battery_data_module_remaining_ah_final = 0.0
                Battery_data_battery_status_final = ''


            if Solar_data:
                solar_ip_voltage = Solar_data[6:10]
                solar_ip_current = Solar_data[10:14]
                solar_status = Solar_data[14:18]
                solar_dc_op_voltage = Solar_data[18:22]
                solar_dc_op_current = Solar_data[22:26]
                solar_ambient_temp = Solar_data[26:30]
                solar_delta_temp = Solar_data[30:34]
                solar_HWGrpId_Ver_Rev = Solar_data[34:82]
                solar_serial_num = Solar_data[82:114]



                solar_ip_voltage_conv = hex_to_decimal(solar_ip_voltage)
                solar_ip_current_conv = hex_to_decimal(solar_ip_current)
                solar_status_conv = hex_to_decimal(solar_status)
                solar_dc_op_voltage_conv = hex_to_decimal(solar_dc_op_voltage)
                solar_dc_op_current_conv = hex_to_decimal(solar_dc_op_current)
                solar_ambient_temp_conv = hex_to_decimal(solar_ambient_temp)
                solar_delta_temp_conv = hex_to_decimal(solar_delta_temp)
                solar_HWGrpId_Ver_Rev_conv = hex_to_ascii(solar_HWGrpId_Ver_Rev)
                solar_serial_num_conv = hex_to_ascii(solar_serial_num)


                solar_ip_voltage_final = solar_ip_voltage_conv
                solar_ip_current_final = solar_ip_current_conv/100
                solar_status_final = solar_status_conv
                solar_dc_op_voltage_final = solar_dc_op_voltage_conv/10
                solar_dc_op_current_final = solar_dc_op_current_conv/10
                solar_ambient_temp_final = solar_ambient_temp_conv/10
                solar_delta_temp_final = solar_delta_temp_conv/10
                solar_HWGrpId_Ver_Rev_final = solar_HWGrpId_Ver_Rev_conv
                solar_serial_num_final = solar_serial_num_conv
            else:
                solar_ip_voltage_final = 0.0
                solar_ip_current_final = 0.0
                solar_status_final = 0.0
                solar_dc_op_voltage_final = 0.0
                solar_dc_op_current_final = 0.0
                solar_ambient_temp_final = 0.0
                solar_delta_temp_final = 0.0
                solar_HWGrpId_Ver_Rev_final = ''
                solar_serial_num_final = ''



            if Water_Leak_voltage:
                Water_Leak_voltage = float(Water_Leak_voltage)
                if Water_Leak_voltage < 2.0:
                    Water_Leak_voltage_status = '1'
                else:
                    Water_Leak_voltage_status = '0'
            else:
                Water_Leak_voltage_status = ''



            try:
                last_posted_datetime_ins = LiveData.objects.get(DeviceID=DeviceID)
                last_posted_datetime = last_posted_datetime_ins.received_datetime 
            except:
                last_posted_datetime = timezone.now() - timedelta(seconds=62)
                # last_posted_datetime = datetime.strptime(timezone.now().strftime("%Y-%m-%d %H:%M:%S.%f"),"%Y-%m-%d %H:%M:%S.%f")


            # Update or create the LiveData record
            livedata_ins, created = LiveData.objects.update_or_create(
                DeviceID=DeviceID,
                defaults={
                    'packet_datetime' : datetime_value,
                    'received_datetime' : timezone.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
                    'leakage_sensor': leakage_sens,
                    'rack_temperature_sensor': rack_temp_sens,
                    'ambient_temperature_sensor': ambient_temp_sens,
                    'smoke_sensor': smoke_sens,
                    'ath_humidity_sensor': ath_humi_sens,
                    'Water_Leak_voltage' : Water_Leak_voltage,
                    'Water_Leak_voltage_status' : Water_Leak_voltage_status,
                    'ath_temperature_sensor': ath_temp_sens,
                    'door_sensor': door_sensor,
                    'door_lock_sensor': door_lock_sensor,
                    'fan_relay_status': fan_relay_status,
                    'fan_feedback': fan_feedback,
                    'relay_auxillary': relay_auxillary,
                    'master_key_lock_open' : master_key_lock_open,
                    'wrong_password_system_locked' : wrong_password_system_locked,
                    'wrong_password_count':wrong_password_count,
                    'low_battery_time' : low_battery_time,
                    'input_voltage' : input_voltage,
                    'output_voltage' : output_voltage,
                    'system_voltage' : system_voltage,
                    'system_load' : system_load,
                    'MBD' : MBD,
                    'BatteryInstantCapacity' : BatteryInstantCapacity,
                    'SOC' : SOC,
                    'TotalBatteryCurrent' : TotalBatteryCurrent,
                    'NumberOfModulus' : NumberOfModulus,
                    'ModulesCellVoltage' : ModulesCellVoltage,
                    'ChargeOverCurrentL1' : ChargeOverCurrentL1,
                    'NumberOfSPVPanels' : NumberOfSPVPanels,
                    'RatingOfSPVPanels' : RatingOfSPVPanels,
                    'NumberOfPanelsConnected' : NumberOfPanelsConnected,
                    'NumberOfFaultyPanels' : NumberOfFaultyPanels,
                    'access_control_battery_soc' : access_control_battery_soc,
                    'poweroff_accessed_userpwd' : poweroff_accessed_userpwd.replace(' ','').split(',') if poweroff_accessed_userpwd else '',

                    
                    'Battery_data' : Battery_data,
                    'Inverter_data' : Inverter_data,
                    'Solar_data' : Solar_data,
                    'Rectifier1_data' : Rectifier1_data,
                    'Rectifier2_data' : Rectifier2_data,
                    'Alaram_status' : Alaram_status,
                    'Battery_estimated_data' : Battery_estimated_data,


                    'extracting_inv_serial_num_ascii' : extracting_inv_serial_num_ascii,
                    'extracting_inv_status_decimal' : extracting_inv_status_decimal,
                    'extracting_inv_ac_op_voltage_decimal' : extracting_inv_ac_op_voltage_decimal,
                    'extracting_current_decimal' : extracting_current_decimal,
                    'extracting_dc_ip_voltage_decimal' : extracting_dc_ip_voltage_decimal,
                    'extracting_temp_decimal' : extracting_temp_decimal,
                    'extracting_software_ver_hex_ascii':extracting_software_ver_hex_ascii,

                    'Batterydata_battery_current_decimal_final': Batterydata_battery_current_decimal_final,
                    'Batterydata_battery_voltage_decimal_final': Batterydata_battery_voltage_decimal_final,
                    'Batterydata_Battery_soc_decimal_final': Batterydata_Battery_soc_decimal_final,
                    'Batterydata_battery_soh_decimal_final': Batterydata_battery_soh_decimal_final,
                    'Batterydata_cell_min_voltage_decimal_final': Batterydata_cell_min_voltage_decimal_final,
                    'Batterydata_cell_max_volatge_decimal_final': Batterydata_cell_max_volatge_decimal_final,
                    'Batterydata_cell_max_temp_decimal_final': Batterydata_cell_max_temp_decimal_final,
                    'Batterydata_cycles_count_decimal_final': Batterydata_cycles_count_decimal_final,
                    'Batterydata_Total_battery_capcity_decimal_final': Batterydata_Total_battery_capcity_decimal_final,
                    'Batterydata_serial_number_ascii_final':Batterydata_serial_number_ascii_final,


                    'Rectifier1_Ac_input_voltage_final' : Rectifier1_Ac_input_voltage_final,
                    'Rectifier1_Ac_input_Current_final' : Rectifier1_Ac_input_Current_final,
                    'Rectifier1_AC_Frequency_final' : Rectifier1_AC_Frequency_final,
                    'Rectifier1_Status_final' : Rectifier1_Status_final,
                    'Rectifier1_DC_Output_Voltage_final' : Rectifier1_DC_Output_Voltage_final,
                    'Rectifier1_DC_Output_Current_final' : Rectifier1_DC_Output_Current_final,
                    'Rectifier1_Ambient_Temperature_final' : Rectifier1_Ambient_Temperature_final,
                    'Rectifier1_Delta_Temperature_final' : Rectifier1_Delta_Temperature_final,
                    'Rectifier1_HWGrpId_Ver_Rev_final' : Rectifier1_HWGrpId_Ver_Rev_final,
                    'Rectifier1_Serial_num_final' : Rectifier1_Serial_num_final,
                    'Rectifier2_Ac_input_voltage_final' : Rectifier2_Ac_input_voltage_final,
                    'Rectifier2_Ac_input_Current_final' : Rectifier2_Ac_input_Current_final,
                    'Rectifier2_AC_Frequency_final' : Rectifier2_AC_Frequency_final,
                    'Rectifier2_Status_final' : Rectifier2_Status_final,
                    'Rectifier2_DC_Output_Voltage_final' : Rectifier2_DC_Output_Voltage_final,
                    'Rectifier2_DC_Output_Current_final' : Rectifier2_DC_Output_Current_final,
                    'Rectifier2_Ambient_Temperature_final' : Rectifier2_Ambient_Temperature_final,
                    'Rectifier2_Delta_Temperature_final' : Rectifier2_Delta_Temperature_final,
                    'Rectifier2_HWGrpId_Ver_Rev_final' : Rectifier2_HWGrpId_Ver_Rev_final,
                    'Rectifier2_Serial_num_final' : Rectifier2_Serial_num_final,

                    'Battery_data_battery_bank_estimated_backup_time_final':Battery_data_battery_bank_estimated_backup_time_final,
                    'Battery_data_module_remaining_ah_final':Battery_data_module_remaining_ah_final,
                    'Battery_data_battery_status_final':Battery_data_battery_status_final,


                    'solar_ip_voltage' : solar_ip_voltage_final,
                    'solar_ip_current' : solar_ip_current_final,
                    'solar_status' : solar_status_final,
                    'solar_dc_op_voltage' : solar_dc_op_voltage_final,
                    'solar_dc_op_current' : solar_dc_op_current_final,
                    'solar_ambient_temp' : solar_ambient_temp_final,
                    'solar_delta_temp' : solar_delta_temp_final,
                    'solar_HWGrpId_Ver_Rev' : solar_HWGrpId_Ver_Rev_final,
                    'solar_serial_num' : solar_serial_num_final,

                    'fan_temp1_setting': fan_temp1_setting,
                    'fan_temp2_setting': fan_temp2_setting,
                    'fan_temp3_setting': fan_temp3_setting,


                    'fw_upgrade_controller' : fw_upgrade_controller,
                    'fw_upgrade_hups' : fw_upgrade_hups,
                    'fw_upgrade_processor' : fw_upgrade_processor,


                    'ip_address' : ip_address,
                    'subnet' : subnet,
                    'default_gateway' : default_gateway,

                }
            )

            ControllerPowerOffLogs_ResponseFlag.objects.get_or_create(DeviceID=DeviceID)
            
            poweroff_users = 0
            
            
            ResponseFlag_ins = ControllerPowerOffLogs_ResponseFlag.objects.get(DeviceID=DeviceID)
            poweron_datetime = timezone.now()   

            time_difference = (poweron_datetime - last_posted_datetime).total_seconds()
           
            if time_difference > 60:
                time_flag = 1
            else:
                time_flag = 0
            
            if poweroff_accessed_userpwd:
                if time_flag:
                    poweroff_accessed_userpwd = poweroff_accessed_userpwd.replace(' ','').split(',')

                    poweroff_datetime = last_posted_datetime
                    
                    for ele in poweroff_accessed_userpwd:
                        if ele:
                            user_from_pwd_ins = LoginDetails.objects.get(password = ele,DeviceID = DeviceID)
                            user_from_pwd = user_from_pwd_ins.user_id

                            try:
                                ins = ControllerPowerOffLogs.objects.create(
                                    DeviceID = DeviceID,
                                    poweroff_datetime = poweroff_datetime,
                                    poweron_datetime = poweron_datetime,
                                    user = user_from_pwd,
                                    pwd = ele,
                                    )                              
                            except:
                                pass
                    poweroff_users = 1
                    ResponseFlag_ins.ResponseFlag = True
                    ResponseFlag_ins.save()
                else:
                    if ResponseFlag_ins.ResponseFlag:
                        poweroff_users = 1
                        ResponseFlag_ins.ResponseFlag = False
                        ResponseFlag_ins.save()

            
            ### ACCESS DETAILS ###
            for user_id, access_info in json_data.get('AccessDetails', {}).items():
                # Split the access info into parts; missing values will be empty strings
                password, login_datetime, logout_datetime, photo_folder_dir = access_info.split(',')

                if user_id:
                    # Convert the login datetime string to a datetime object using the helper function
                    login_dt = parse_datetime(login_datetime)
            
                    # If logout_datetime is provided (i.e., not empty), parse it too
                    logout_dt = (
                        parse_datetime(logout_datetime)  # Convert to datetime using the same helper function
                        if logout_datetime.strip() else None  # If logout string is empty, set to None
                    )

                    # Update or create the AccessDetails record
                    accessdetails_ins, created = AccessDetails.objects.update_or_create(
                        user_id=user_id,
                        DeviceID =  DeviceID,
                        defaults={
                            'password': password,
                            'login_datetime': login_dt,
                            'logout_datetime': logout_dt,  # This will be None if logout_datetime is missing
                            'photo_folder_dir': photo_folder_dir,
                        }
                    )
            
            ### ACCESS DETAILS ###
            for user_id, access_info in json_data.get('AccessDetails', {}).items():
                # Split access_info into its respective parts
                password, login_datetime, logout_datetime, photo_folder_dir = access_info.split(',')

                if user_id:
                   # Convert the login datetime string to a datetime object using the helper function
                    login_dt = parse_datetime(login_datetime)
            
                    # If logout_datetime is provided (i.e., not empty), parse it too
                    logout_dt = (
                        parse_datetime(logout_datetime)  # Convert to datetime using the same helper function
                        if logout_datetime.strip() else None  # If logout string is empty, set to None
                    )
                    
                    # Dynamically create the table name based on DeviceID and user_id
                    table_name = f'tbl_device_{DeviceID}_user_{user_id}'

                    # Call function to create the table if it doesn't exist
                    create_table_if_not_exists(table_name)

                    # Check if there's an existing row with the same user_id and login_datetime and logout_datetime as NULL
                    with connection.cursor() as cursor:
                        cursor.execute(f"""
                            SELECT id FROM {table_name} 
                            WHERE user_id = %s AND login_datetime = %s AND logout_datetime IS NULL
                        """, [user_id, login_dt])

                        existing_row = cursor.fetchone()  # Fetch the first matching row if it exists

                        if existing_row:
                            # If a row exists and logout_datetime is now available, update that row
                            if logout_dt:
                                cursor.execute(f"""
                                    UPDATE {table_name}
                                    SET logout_datetime = %s
                                    WHERE id = %s
                                """, [logout_dt, existing_row[0]])
                            else:
                                # Otherwise, continue updating the existing row with the latest data
                                cursor.execute(f"""
                                    UPDATE {table_name}
                                    SET password = %s, photo_folder_dir = %s
                                    WHERE id = %s
                                """, [password, photo_folder_dir, existing_row[0]])

                        else:
                            # If no existing row was found and logout_dt is None, insert a new row
                            cursor.execute(f"""
                                INSERT INTO {table_name} 
                                (user_id, password, login_datetime, logout_datetime, photo_folder_dir)
                                VALUES (%s, %s, %s, %s, %s)
                            """, [user_id, password, login_dt, logout_dt, photo_folder_dir])


            #Add default values to SensorConfig Model
            sensor_config, created = SensorConfig.objects.get_or_create(DeviceID=DeviceID)

            #Add default values to SensorConfig Model
            sitesettings_config, created = SiteSettings.objects.get_or_create(DeviceID=DeviceID,
                                                                              defaults={
                                                                                'host_name':f'Host{DeviceID}'
                                                                              })

            #2 relay changing from frontend
            RelayStatus_config, created = RelayStatus.objects.get_or_create(
                DeviceID=DeviceID,
                defaults={
                    'Door_unlocking_from_ui' : door_sensor,
                }
                )

            both_relay_status = RelayStatus.objects.get(DeviceID=DeviceID)
            relay1_status = both_relay_status.relay1_status
            relay2_status = both_relay_status.relay2_status

            relay_concat = relay1_status+relay2_status

            if relay_concat != device_live_relay_status:
                relay_status_for_response = relay_concat
            else:
                relay_status_for_response = ''

            #wrong_password_system_locked
            
            # DoorResetStatus_config, created = DoorResetStatus.objects.get_or_create(DeviceID=DeviceID)
            
            # if wrong_password_system_locked == '1':
            #     door_reset_status = DoorResetStatus.objects.get(DeviceID=DeviceID)
            #     current_status = door_reset_status.DoorResetStatus
            #     if current_status == '1':
            #         door_lock_reset_status_for_response = '1'
            #         door_reset_status.DoorResetStatus = '0'
            #         door_reset_status.save()
            #     else:
            #         door_lock_reset_status_for_response = ''
            # else:
            #     door_lock_reset_status_for_response = ''


            DoorResetStatus_config, created = DoorResetStatus.objects.get_or_create(DeviceID=DeviceID)
            door_reset_status = DoorResetStatus.objects.get(DeviceID=DeviceID)

            if wrong_password_system_locked == '1':
                if wrong_password_system_locked == '1' and door_reset_status.DoorResetStatus=='1':
                        door_lock_reset_status_for_response = '1'  
                else:
                    door_lock_reset_status_for_response = ''
            else:
                door_reset_status.DoorResetStatus = '0'
                door_reset_status.save()
                door_lock_reset_status_for_response = ''


            #FanTemperatureSetting
            FanTemperatureSetting_config, created = FanTemperatureSetting.objects.get_or_create(DeviceID=DeviceID)
            
            # Check if any of the three temperature values have changed compared to what's in the DB
            if (
                FanTemperatureSetting_config.Temperature_1 != fan_temp1_setting or
                FanTemperatureSetting_config.Temperature_2 != fan_temp2_setting or
                FanTemperatureSetting_config.Temperature_3 != fan_temp3_setting
               ):
                # Create a dictionary to indicate the changed settings (for logging or sending elsewhere)
                Fan_temp_setting = {
                    "Fan_temp_setting_changes": f"Temp_Set:{FanTemperatureSetting_config.Temperature_1},{FanTemperatureSetting_config.Temperature_2},{FanTemperatureSetting_config.Temperature_3}"
                }
            else:
                Fan_temp_setting={}



            #DOOR UNLOCKING FROM UI
            Door_unlock_response = ''

            if door_sensor == RelayStatus_config.Door_unlocking_from_ui:
                RelayStatus_config.user_action = '0'
                RelayStatus_config.save()
            else:
                if RelayStatus_config.user_action == '0':
                    RelayStatus_config.Door_unlocking_from_ui = door_sensor
                    RelayStatus_config.save()
                else:
                    if RelayStatus_config.Door_unlocking_from_ui == '0':
                        Door_unlock_response = "Door_Locking"
                    elif RelayStatus_config.Door_unlocking_from_ui == '1':
                        Door_unlock_response = "Door_Unlocking"


            #Firmware upgrade response
            FirmwareUpgrade_ins,FirmwareUpgrade_created = FirmwareUpgrade.objects.get_or_create(DeviceID = DeviceID)

            fw_upgrade_processor_response = '0'
            fw_upgrade_controller_response = '0'
            fw_upgrade_hups_response = '0'
            

            if fw_upgrade_processor:
                try:
                    a = FirmwareUpgradeLogs.objects.filter(DeviceID=DeviceID, file_type='Processor').last()
                    a.completion_time = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
                    a.save(update_fields=['completion_time'])
                except:
                    pass
                FirmwareUpgrade_ins.fw_processor_bit = False
                    
            if fw_upgrade_controller:
                try:
                    b = FirmwareUpgradeLogs.objects.filter(DeviceID=DeviceID, file_type='Controller').last()
                    b.completion_time = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
                    b.save(update_fields=['completion_time'])
                except:
                    pass
                FirmwareUpgrade_ins.fw_controller_bit = False

            if fw_upgrade_hups:
                try:
                    c = FirmwareUpgradeLogs.objects.filter(DeviceID=DeviceID, file_type='HUPS').last()
                    c.completion_time = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
                    c.save(update_fields=['completion_time'])
                except:
                    pass
                FirmwareUpgrade_ins.fw_hups_bit = False

            FirmwareUpgrade_ins.save()


            if FirmwareUpgrade_ins.fw_processor_bit:
                fw_upgrade_processor_response = "1"
            if FirmwareUpgrade_ins.fw_controller_bit:
                fw_upgrade_controller_response = "1"
            if FirmwareUpgrade_ins.fw_hups_bit:
                fw_upgrade_hups_response = "1"                    
            

            ### LOGIN DETAILS ###
            # Step 1: Parse incoming user data from JSON LoginDetails
            incoming_login_details = json_data.get('LoginDetails', '')
            incoming_login_details = incoming_login_details.replace(' ', '')
            if not incoming_login_details:
                new_users = []
                updated_users = []
                removed_users = []
                db_users = LoginDetails.objects.filter(DeviceID=DeviceID)
                for i in db_users:
                    new_users.append({
                            "user_id": i.user_id,
                            "password": i.password,
                            "username": i.username,
                            "server_last_updated_time":i.server_last_updated_datetime.strftime('%Y-%m-%d %H:%M:%S')
                        })

            else:
                incoming_users = [details.lstrip().split(':') for details in incoming_login_details.split(',')]
                
                # Dictionary for easier access to `user_id: password`
                incoming_users_dict = {user[0]: user[1] for user in incoming_users}
                
                # Step 2: Get all existing users from the LoginDetails model
                db_users = LoginDetails.objects.filter(DeviceID=DeviceID)
                db_users_dict = {db_user.user_id: db_user.password for db_user in db_users}

                # Step 3: Initialize lists for new, updated, and removed users
                new_users = []
                updated_users = []
                removed_users = []

                # Step 4: Identify new users (present in DB but not in incoming data)
                for user_id, password in db_users_dict.items():
                    if user_id not in incoming_users_dict:
                        new_users.append({
                            "user_id": user_id,
                            "password": password,
                            "username": db_users.get(user_id=user_id).username,
                            "server_last_updated_time": db_users.get(user_id=user_id).server_last_updated_datetime.strftime('%Y-%m-%d %H:%M:%S')
                        })

                # Step 5: Identify removed users (in incoming data but not in DB)
        
                for user_id in incoming_users_dict:
                    if user_id not in db_users_dict:
                        removed_users.append({
                            "rid": user_id
                        })

                # Step 6: Identify updated users (existing in both but password differs)
                for user_id, password in incoming_users_dict.items():
                    if user_id in db_users_dict and db_users_dict[user_id] != password:
                        db_user = db_users.get(user_id=user_id)
                        updated_users.append({
                            "uid": user_id,
                            "up": db_user.password,
                            "uu": db_user.username,
                            "ust": db_user.server_last_updated_datetime.strftime('%Y-%m-%d %H:%M:%S')
                        })

            # Step 7: Prepare response JSON with new, updated, and removed users
            if new_users or updated_users or removed_users or relay_status_for_response or door_lock_reset_status_for_response or poweroff_users or Fan_temp_setting or Door_unlock_response or int(fw_upgrade_processor_response) or int(fw_upgrade_controller_response) or int(fw_upgrade_hups_response):
                response_data = {
                    "new_users": new_users,
                    "updated_users": updated_users,
                    "removed_users": removed_users,
                    "relay_status" :[] if relay_status_for_response == '' else {"relay_1and2": relay_status_for_response,},
                    "door_lock":[] if door_lock_reset_status_for_response == '' else {"door_lock_reset_status": door_lock_reset_status_for_response,},
                    "poweroff_users" :[] if not poweroff_users else {"poweroff_users_recieved" : "1",},
                    "Fan_temp_setting" :[] if not Fan_temp_setting else Fan_temp_setting,
                    "Door_unlock_from_ui" :[] if not Door_unlock_response else {"Door_unlock_from_ui_changes" : Door_unlock_response},
                    "fw_upgrade_controller" : [] if (fw_upgrade_controller_response+fw_upgrade_processor_response)=='00' else {"fw_upgrade_controller_response":(fw_upgrade_controller_response+fw_upgrade_processor_response)},
                    "fw_upgrade_hups" : [] if fw_upgrade_hups_response == '0' else {"fw_upgrade_hups_response":fw_upgrade_hups_response},
                }
               
                
            else:
                # If no changes, send "no_change"
                response_data = {"no_change": "OK"}


            # Prepare alarm data - creating uuid
            alarm_data = {
                'smoke_sensor': smoke_sens,
                'leakage_sensor': leakage_sens,
                'Water_Leak_voltage_status': Water_Leak_voltage_status,
                'rack_temperature_sensor': rack_temp_sens,
                'Alaram_status': Alaram_status,
                'fan_feedback' : fan_feedback,
                'fan_relay_status' : fan_relay_status,
                # Add any other alarm-related fields
            }
            
            

            # Store active alarms for creating uuid
            store_active_alarms(DeviceID, alarm_data, timezone.now())



            upload_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads')
            
            device_user_folder = os.path.join(upload_dir, f"{DeviceID}")
            
            # Create the folder if it doesn't exist
            if not os.path.exists(device_user_folder):
                os.makedirs(device_user_folder)



            col = (
                    DeviceID,
                    timezone.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
                    leakage_sens,
                    rack_temp_sens,
                    ambient_temp_sens,
                    smoke_sens,
                    ath_humi_sens,
                    Water_Leak_voltage,
                    Water_Leak_voltage_status,
                    ath_temp_sens,
                    door_sensor,
                    door_lock_sensor,
                    fan_relay_status,
                    fan_feedback,
                    relay_auxillary,
                    master_key_lock_open,
                    wrong_password_system_locked,
                    low_battery_time,
                    input_voltage,
                    output_voltage,
                    system_voltage,
                    system_load,
                    MBD,
                    BatteryInstantCapacity,
                    SOC,
                    TotalBatteryCurrent,
                    NumberOfModulus,
                    ModulesCellVoltage,
                    ChargeOverCurrentL1,
                    NumberOfSPVPanels,
                    RatingOfSPVPanels,
                    NumberOfPanelsConnected,
                    NumberOfFaultyPanels,
                    access_control_battery_soc,
                    json_data.get('LiveData', {}).get('poweroff_accessed_userpwd', ''),
                    Battery_data,
                    Inverter_data,
                    Solar_data,
                    Rectifier1_data,
                    Rectifier2_data,
                    Alaram_status,
                    Battery_estimated_data,
                    extracting_inv_serial_num_ascii,
                    extracting_inv_status_decimal,
                    extracting_inv_ac_op_voltage_decimal,
                    extracting_current_decimal,
                    extracting_dc_ip_voltage_decimal,
                    extracting_temp_decimal,
                    extracting_software_ver_hex_ascii,
                    Batterydata_battery_current_decimal_final,
                    Batterydata_battery_voltage_decimal_final,
                    Batterydata_Battery_soc_decimal_final,
                    Batterydata_battery_soh_decimal_final,
                    Batterydata_cell_min_voltage_decimal_final,
                    Batterydata_cell_max_volatge_decimal_final,
                    Batterydata_cell_max_temp_decimal_final,
                    Batterydata_cycles_count_decimal_final,
                    Batterydata_Total_battery_capcity_decimal_final,
                    Batterydata_serial_number_ascii_final,
                    Rectifier1_Ac_input_voltage_final,
                    Rectifier1_Ac_input_Current_final,
                    Rectifier1_AC_Frequency_final,
                    Rectifier1_Status_final,
                    Rectifier1_DC_Output_Voltage_final,
                    Rectifier1_DC_Output_Current_final,
                    Rectifier1_Ambient_Temperature_final,
                    Rectifier1_Delta_Temperature_final,
                    Rectifier1_HWGrpId_Ver_Rev_final,
                    Rectifier1_Serial_num_final,
                    Rectifier2_Ac_input_voltage_final,
                    Rectifier2_Ac_input_Current_final,
                    Rectifier2_AC_Frequency_final,
                    Rectifier2_Status_final,
                    Rectifier2_DC_Output_Voltage_final,
                    Rectifier2_DC_Output_Current_final,
                    Rectifier2_Ambient_Temperature_final,
                    Rectifier2_Delta_Temperature_final,
                    Rectifier2_HWGrpId_Ver_Rev_final,
                    Rectifier2_Serial_num_final,
                    Battery_data_battery_bank_estimated_backup_time_final,
                    Battery_data_module_remaining_ah_final,
                    Battery_data_battery_status_final,
                    solar_ip_voltage_final,
                    solar_ip_current_final,
                    solar_status_final,
                    solar_dc_op_voltage_final,
                    solar_dc_op_current_final,
                    solar_ambient_temp_final,
                    solar_delta_temp_final,
                    solar_HWGrpId_Ver_Rev_final,
                    solar_serial_num_final,

                )
            
            #STORE PROCEDURE FOR ALARM REPORT
            with connection.cursor() as cursor:
                cursor.callproc('Sproc_AlarmReportTable',col )


            # if DeviceID == '123457':
            #     return JsonResponse({"error":"created error"}, status=400)

            # logging.error(f'DeviceID-{DeviceID} && ressssponssee-data{response_data}')

            #creating password for rack signup
            LoginDetails.objects.get_or_create(DeviceID = DeviceID , user_id = DeviceID[len(DeviceID)-4:len(DeviceID)],
                                            defaults = {
                                            'username' : DeviceID[len(DeviceID)-4:len(DeviceID)],
                                            'password' : DeviceID[len(DeviceID)-4:len(DeviceID)],
                                            })
            device_logger.error(f"response-{DeviceID} - r - {response_data}")
            # Return the response
            return JsonResponse(response_data, status=200)

    except Exception as e:
        msg = {'error': str(e)}
        try:
            logging.error(f"request.body - {request.body}")
        except:
            pass
        logging.exception('json')
        logging.error(f'json exception error - {msg}')

        if check_poweroff_accessed_userpwd_exception(request):
            response_data = {
                    "new_users": [],
                    "updated_users": [],
                    "removed_users": [],
                    "relay_status" :[],
                    "door_lock":[],
                    "poweroff_users": {"poweroff_users_recieved": "1"},
                    "Fan_temp_setting" :[],
                    "Door_unlock_from_ui" :[],
                    "fw_upgrade_controller" : [],
                    "fw_upgrade_hups" : [],
                }
            try:
                logging.error(f'error for forward slash response - {request.body} - reee - {response_data}')
            except Exception as e:
                logging.error(f'except error for forward slash response - {request.body} - error - {str(e)}')

            return JsonResponse(response_data)

        return JsonResponse(msg, status=400)

#=====================================================================================

# @csrf_exempt
# def receive_image(request):
#     # Check if the request method is POST
#     try:
#         if request.method == 'POST':
#             # Check if a file named 'image' was included in the request
#             if 'image' in request.FILES:
#                 # Get the uploaded file from the request
#                 image_file = request.FILES['image']
#                 # did = request.POST['DeviceID']
#                 # uid = request.POST['UserID']

#                 image_name = image_file.name
#                 image_name_lst= image_name.split('_')

#                 did = image_name_lst[0]
        
#                 # Define the path to the directory where images will be saved
#                 # Assuming settings.BASE_DIR is the project root
#                 upload_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads')
                
#                 # Create the uploads directory if it doesn't exist
#                 if not os.path.exists(upload_dir):
#                     os.makedirs(upload_dir)
                
#                 # Create the device-user-specific folder (did_uid)
#                 device_user_folder = os.path.join(upload_dir, f"{did}")
                
#                 # Create the folder if it doesn't exist
#                 if not os.path.exists(device_user_folder):
#                     os.makedirs(device_user_folder)
                
#                 # Define the full path for the new file inside the specific folder
#                 file_path = os.path.join(device_user_folder, image_file.name)
                
#                 # Save the file by writing its contents to the file path
#                 with open(file_path, 'wb') as f:
#                     for chunk in image_file.chunks():
#                         f.write(chunk)
        
#                 # Send a JSON response back to the client
#                 return JsonResponse({'message': 'Image received successfully!'})
        
#             # If no file was found in the request, return an error
#             else:
#                 return JsonResponse({'error': 'No file uploaded'}, status=400)
#     except:
#         return JsonResponse({'error': 'pass'}, status=400)
    
#     # If the request method is not POST, return a method not allowed response
#     return JsonResponse({'error': 'Method not allowed'}, status=405)



# @csrf_exempt
# def receive_image(request):

#     try:
#         try:
#             logging.error(f"request is - {request}")
#         except:
#             pass 
            
#         # Check if request method is POST
#         if request.method == 'POST':

#             logging.error(f"photo received")
            
#             # Check if an image file is included in the request
#             if 'image' in request.FILES:
#                 # Get the uploaded image file
#                 image_file = request.FILES['image']

#                 # Extract filename (e.g., "D1001_20240524-141212.jpg")
#                 image_name = image_file.name

#                 try:
#                     logging.error(f"image name-{image_name}")
#                 except:
#                     pass

#                 logging.error(f"xximage - 1")

#                 # Split name using '_' to get Device ID (e.g., "D1001")
#                 image_name_lst = image_name.split('_')

#                 logging.error(f"xximage - 2")

#                 did = image_name_lst[0]  # First part is Device ID

#                 logging.error(f"xximage - 3")

#                 # Set the base upload directory: /media/uploads/
#                 upload_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads')
#                 if not os.path.exists(upload_dir):
#                     os.makedirs(upload_dir)  # Create if not exists
#                 logging.error(f"xximage - 4")

#                 # Create a subfolder for the device: /media/uploads/D1001/
#                 device_user_folder = os.path.join(upload_dir, f"{did}")
#                 logging.error(f"xximage - 5")
#                 if not os.path.exists(device_user_folder):
#                     os.makedirs(device_user_folder)
#                 logging.error(f"xximage - 6")

#                 # Open the uploaded image using Pillow
#                 img = Image.open(image_file)
#                 logging.error(f"xximage - 7")

#                 # Convert to RGB if the image is in RGBA or P (palette) mode to ensure JPEG compatibility
#                 if img.mode in ("RGBA", "P"):
#                     img = img.convert("RGB")
#                 logging.error(f"xximage - 8")

#                 # Prepare a memory buffer for compressed image
#                 buffer = BytesIO()
#                 logging.error(f"xximage - 9")

#                 # Start with quality 85 (decent balance between size and quality)
#                 quality = 85
#                 logging.error(f"xximage - 10")

#                 # Save the image to buffer as JPEG with current quality
#                 img.save(buffer, format='JPEG', quality=quality)
#                 logging.error(f"xximage - 11")

#                 # Check image size in KB
#                 size_kb = buffer.tell() / 1024

#                 logging.error(f"xximage - 12")

#                 # If size > 650 KB, reduce quality step-by-step
#                 while size_kb > 650 and quality > 20:
#                     buffer.seek(0)        # Reset buffer pointer to beginning
#                     buffer.truncate(0)    # Clear buffer content
#                     quality -= 5          # Reduce quality
#                     img.save(buffer, format='JPEG', quality=quality)
#                     size_kb = buffer.tell() / 1024  # Update size
#                 logging.error(f"xximage - 13")

#                 # Final file path with .jpg extension (even if original was .png or .jpeg)
#                 file_path = os.path.join(device_user_folder, os.path.splitext(image_name)[0] + '.jpg')

#                 logging.error(f"xximage - 14")

#                 # Write compressed image bytes from buffer to disk
#                 with open(file_path, 'wb') as f:
#                     f.write(buffer.getvalue())

#                 logging.error(f"xximage - 15")

#                 # Return success response
#                 return JsonResponse({'message': 'Image received and compressed successfully!'})

#             else:
#                 # No file found in the request
#                 return JsonResponse({'error': 'No file uploaded'}, status=400)
#         else:
            
#             logging.error("GET req working")
#             return HttpResponse("API OK")
#     except Exception as e:
#         # Return error message if something fails
#         try:
#             logging.exception(f"image error--")
#         except:
#             logging.error(f"image error")
#             pass
            
#         return JsonResponse({'error': str(e)}, status=400)

#     # Return 405 if method is not POST
#     return JsonResponse({'error': 'Method not allowed'}, status=405)  



@csrf_exempt
def receive_image(request):  # Define a Django view function to receive an image

    # try:
    #     logging.error(f'image r body-{request.body}')
    # except:
    #     pass
    try:
        logging.error("-----------------------------------------------------------------")
       
        try:
            logging.error(f"request.FILES is - {request.FILES.get('image', 'no image file')}")
        except:
            logging.error(f"request.FILES except block")


        if request.method == 'POST':  # Proceed only if the request is POST
            logging.error(f"photo received")

            if 'image' in request.FILES:  # Check if an image was sent in the request
                image_file = request.FILES['image']  # Get the uploaded image
                image_name = image_file.name  # Extract image file name
                
                image_name_lst = image_name.split('_')  # Split file name to get Device ID
                did = image_name_lst[0]  # Device ID is the first part

                # Set directory to save the image
                upload_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads')
                if not os.path.exists(upload_dir):
                    os.makedirs(upload_dir)  # Create directory if not present

                # Create device-specific subfolder
                device_user_folder = os.path.join(upload_dir, f"{did}")
                if not os.path.exists(device_user_folder):
                    os.makedirs(device_user_folder)

                # Open the image using Pillow
                img = Image.open(image_file)
                logging.error("xxxx - 2")
                # Convert to RGB if image is in incompatible mode (RGBA or P)
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")

                # Resize large images to avoid MemoryError
                max_dimension = 1920
                if img.height > max_dimension or img.width > max_dimension:
                    img.thumbnail((max_dimension, max_dimension))  # Resize keeping aspect ratio

                buffer = BytesIO()  # Create memory buffer for compressed image
                quality = 85  # Start with 85% quality

                try:
                    img.save(buffer, format='JPEG', quality=quality)  # Try saving image to memory
                except MemoryError:
                    logging.exception("MemoryError while saving image. Resizing more and retrying...")
                    img.thumbnail((1280, 1280))  # Resize smaller
                    buffer = BytesIO()  # Reset buffer
                    img.save(buffer, format='JPEG', quality=quality)

                size_kb = buffer.tell() / 1024  # Check size in kilobytes

                # Reduce quality step-by-step if image is too large
                while size_kb > 650 and quality > 20:
                    buffer.seek(0)       # Go back to start of buffer
                    buffer.truncate(0)   # Clear the buffer
                    quality -= 5         # Reduce quality
                    img.save(buffer, format='JPEG', quality=quality)  # Save again with reduced quality
                    size_kb = buffer.tell() / 1024  # Check new size


                try:
                    dt_to_pass_funtion = image_name.split('_')[-1].replace('.jpg','')

                    rt = is_time_difference_more_than_10_minutes(dt_to_pass_funtion)
                    if rt:
                        # ✅ Get current datetime string
                        current_dt_str = datetime.now().strftime("%Y%m%d-%H%M%S")  # e.g., '20250613-160930'

                        # ✅ Replace only the timestamp part (before .jpg) with current datetime
                        name_parts = image_name.rsplit('_', 1)  # Split at last underscore
                        name_without_time = name_parts[0]       # Everything before last timestamp
                        image_name = f"{name_without_time}_{current_dt_str}.jpg"  # Reconstruct filename
                        try:
                            PhotonameChangedLogs.objects.create(
                                DeviceID = did,
                                servertime = current_dt_str,
                                rasberytime = dt_to_pass_funtion,
                                )
                        except:
                            pass
                except:
                    logging.exception('abcabc112233')
                

                # Build the final path to save the image file
                file_path = os.path.join(device_user_folder, os.path.splitext(image_name)[0] + '.jpg')

                with open(file_path, 'wb') as f:  # Open the file in write-binary mode
                    f.write(buffer.getvalue())   # Write image content from memory buffer

                logging.error("-----------------------------------------------------------------")
                
                return JsonResponse({'message': 'Image received and compressed successfully!'})  # Return success

            else:
                logging.error('Image key not present')

                try:
                    # Decode request.body (bytes) to string using UTF-8 and ignore any decoding errors
                    body_str = request.body.decode('utf-8', errors='ignore')
                
                    # Slice only first 500 characters to prevent overlogging
                    logging.error(f'image r body at else- {body_str[:500]}')
                
                except Exception as e:
                    # Log or ignore if something goes wrong during logging
                    pass

                return JsonResponse({'error': 'No file uploaded'}, status=400)  # No image found in request

        else:
            logging.error("GET req working")  # If request is GET, log and return
            return HttpResponse("API OK")

    except Exception as e:
        logging.exception("image error--")  # Log full traceback if exception occurs
        return JsonResponse({'error': str(e)}, status=400)  # Return error message



#=====================================================================================


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next','map')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'new_login.html')


#=====================================================================================

def user_signup_view(request):
    if request.method == 'POST':
        # Extract data from the POST request
        username = request.POST['username']
        password = request.POST['password']
        photo = request.FILES.get('photo')  # Retrieve the uploaded photo from the form

       
        # Check if each field exists in the LoginDetails model separately for distinct messages
        username_exists = User.objects.filter(username=username).exists()
        
        if username_exists:
            messages.error(request, 'Username already exists!!!')

        else:
            # If no conflicts, create a new user in both User and LoginDetails models
            user = User.objects.create_user(username=username, password=password)
            user.save()

            # Save photo with userid as the filename if a photo is uploaded
            user_photo_path = ''
            if photo:
                # Define the directory path to save user photos
                user_photo_dir = os.path.join(settings.BASE_DIR, 'media', 'user_photos')
                os.makedirs(user_photo_dir, exist_ok=True)  # Ensure the directory exists

                # Define the file path with userid as the filename
                user_photo_path = os.path.join(user_photo_dir, f"{username}.jpg")

                # Save the uploaded photo file to the specified path
                with open(user_photo_path, 'wb+') as destination:
                    for chunk in photo.chunks():
                        destination.write(chunk)

                # Store the relative path to the saved photo in the database
                user_photo_path = os.path.join('user_photos', f"{username}.jpg")

            # Create LoginDetails entry with the path to the photo
            UserLoginDetails.objects.create(
                password=password,
                username=username,
                user_photo_dir=user_photo_path,
            )

            messages.success(request, '**User Signup successful!**')
            return redirect('login')

    # Render the signup form if the request is GET or there were errors
    return render(request, 'user_signup_details.html')


#=====================================================================================


def logout_view(request):
    logout(request)
    return redirect('login')


#=====================================================================================


@login_required(login_url='login')
def map(request):
    
    return render(request, 'map.html')

#+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+


def map_api(request):
    # Get the username of the logged-in user
    logged_user = request.user.username

    # Check if the logged user is a staff
    if request.user.is_staff:
        # If the user is a staff, retrieve all device locations
        device_locations = SiteSettings.objects.all()
    else:
        # Step 1: Retrieve DeviceIDs from UserToDeviceMapping where username matches the logged user
        mapped_device_ids = UserToDeviceMapping.objects.filter(username=logged_user).values_list('DeviceID', flat=True)
        
        # Step 2: Filter SiteSettings to get only records with DeviceIDs in mapped_device_ids
        device_locations = SiteSettings.objects.filter(DeviceID__in=mapped_device_ids)

    # Step 3: Bulk fetch related LiveData and SensorConfig for all device IDs
    device_ids = [device.DeviceID for device in device_locations]

    # Get all LiveData entries for the devices and convert to dict for fast lookup
    live_data_map = {
        entry.DeviceID: entry for entry in LiveData.objects.filter(DeviceID__in=device_ids)
    }

    # Get all SensorConfig entries for the devices and convert to dict for fast lookup
    sensor_config_map = {
        entry.DeviceID: entry for entry in SensorConfig.objects.filter(DeviceID__in=device_ids)
    }

    # Step 4: Prepare device data with Communication status and sensor thresholds
    device_data = []
    current_time = timezone.now()  # Call once, not inside loop

    for location in device_locations:
        try:
            latitude = float(location.Latitude)
            longitude = float(location.Longitude)
        except (ValueError, TypeError, AttributeError):
            latitude = None
            longitude = None

        # Initialize Communication status and sensor flags
        Communication = 0
        smoke_sensor = 0
        leakage_sensor = 0
        temperature_high = 0
        temperature_low = 0
        humidity_high = 0
        humidity_low = 0
        received_datetime = None  # Initialize outside try-block

        # Step 5: Use pre-fetched LiveData and SensorConfig
        live_data_entry = live_data_map.get(location.DeviceID)
        sensor_config = sensor_config_map.get(location.DeviceID)

        if live_data_entry:
            received_datetime = live_data_entry.received_datetime

            # Check for communication status
            if received_datetime:
                time_difference = current_time - received_datetime
                if time_difference <= timedelta(minutes=3):
                    Communication = 1

            # Check smoke and leakage sensors
            if live_data_entry.smoke_sensor == "1":
                smoke_sensor = 1
            if live_data_entry.leakage_sensor == "1":
                leakage_sensor = 1

            # Check temperature and humidity thresholds
            if sensor_config:
                try:
                    # Convert to float safely
                    rack_temperature = float(live_data_entry.rack_temperature_sensor)
                    humidity_map = float(live_data_entry.ath_humidity_sensor)

                    if rack_temperature > float(sensor_config.rack_temperature_sensor_high_threshold):
                        temperature_high = 1
                    if rack_temperature < float(sensor_config.rack_temperature_sensor_low_threshold):
                        temperature_low = 1
                    if humidity_map > float(sensor_config.ath_humidity_sensor_high_threshold):
                        humidity_high = 1
                    if humidity_map < float(sensor_config.ath_humidity_sensor_low_threshold):
                        humidity_low = 1
                except (ValueError, TypeError):
                    pass  # Gracefully skip if values can't be converted

        # Append device data
        device_data.append({
            'DeviceID': location.DeviceID,
            'SiteName': location.SiteName,
            'Latitude': latitude,
            'Longitude': longitude,
            'Communication': Communication,
            'SmokeSensor': smoke_sensor,
            'LeakageSensor': leakage_sensor,
            'TemperatureHigh': temperature_high,
            'TemperatureLow': temperature_low,
            'HumidityHigh': humidity_high,
            'HumidityLow': humidity_low,
            'received_datetime': received_datetime,
        })

    # Return JSON response
    return JsonResponse(device_data, safe=False)


#=======================================================================================================


@login_required(login_url='login')
def dashboard(request, DeviceID):
    
    # Fetch the instance of LiveData based on DeviceID
    livedata_ins = LiveData.objects.get(DeviceID=DeviceID)
    FanTemperatureSetting_ins = FanTemperatureSetting.objects.get(DeviceID=DeviceID)

    accessdetails_ins = AccessDetails.objects.filter(DeviceID=DeviceID)
    accessdetails_list = []
    
    
    # Loop through accessdetails_ins and convert datetime fields to string
    for access in accessdetails_ins:
        # Fetch the user photo directory path from LoginDetails based on user_id
        user_photo = None
        try:
            login_details = LoginDetails.objects.get(user_id=access.user_id,DeviceID=DeviceID)
            user_photo = login_details.user_photo_dir  # Path to user's photo
        except LoginDetails.DoesNotExist:
            user_photo = 'Photo not available'  # Handle case where no matching user is found

        # Prepare access dictionary with all details including user_photo
        access_dict = {
            'id': access.id,
            'user_id': access.user_id,
            'user_photo': user_photo,  # Include the user photo path
            'login_datetime': access.login_datetime.strftime('%Y-%m-%d %H:%M:%S'),  # Convert login datetime to string format

            # Handle logout datetime if it exists; otherwise, provide default text
            'logout_datetime': access.logout_datetime.strftime('%Y-%m-%d %H:%M:%S') if access.logout_datetime else 'Not logged out'
        }

        # Append each access detail dictionary to the list
        accessdetails_list.append(access_dict)
      
    # Format the datetime as a string (if necessary)
    datetimee = str(livedata_ins.packet_datetime)

    # Get the filtered images for the DeviceID
    img_dict = filter_device_images(DeviceID)

    # Initialize a dictionary to hold image context data by UserID
    user_images_context = {}

    # Loop through the img_dict and set 'first_image' and 'last_image' for each UserID
    for user_id, images in img_dict.items():
        # Determine first and last image based on the number of images available
        if len(images) == 1:
            first_image = images[0]
            last_image = images[0]
        elif len(images) == 0:
            first_image = None
            last_image = None
        else:
            first_image = images[0]
            last_image = images[-1]

        # Assign to the context dictionary under the UserID key
        user_images_context[user_id] = {
            'first_image': first_image,
            'last_image': last_image,

        }
    
    master_key_lock_open = livedata_ins.master_key_lock_open
    wrong_password_system_locked = livedata_ins.wrong_password_system_locked

    RelayStatus_obj = get_object_or_404(RelayStatus, DeviceID=DeviceID)
    DoorResetStatus_obj = get_object_or_404(DoorResetStatus, DeviceID=DeviceID)

    # Get the current statuses
    relay1_status = RelayStatus_obj.relay1_status
    relay2_status = RelayStatus_obj.relay2_status
    door_unlock_reset_status = DoorResetStatus_obj.DoorResetStatus

    if request.method == 'POST':

        form_type = request.POST.get('form_type')  # Check which form submitted

        # 🔹 Relay1 and Relay2 toggle form
        if form_type == 'relay_form':
            relay1_status_post = request.POST.get('DIn2toggleSwitch', 'off')
            RelayStatus_obj.relay1_status = '1' if relay1_status_post == 'on' else '0'

            relay2_status_post = request.POST.get('DIn3toggleSwitch', 'off')
            RelayStatus_obj.relay2_status = '1' if relay2_status_post == 'on' else '0'

            RelayStatus_obj.save()

        # 🔹 Door Unlock toggle form
        elif form_type == 'door_unlock_form':
            unlock_device_post = request.POST.get('DIn4toggleSwitch', 'off')
            DoorResetStatus_obj.DoorResetStatus = '1' if unlock_device_post == 'on' else '0'
            DoorResetStatus_obj.save()


        elif form_type == 'door_locked_toggle':
            door_lock_toggle_post = request.POST.get('door_locked_toggle', 'off')  # Get value of checkbox
            # Convert 'on' to '1', anything else (including missing) becomes '0'
            RelayStatus_obj.Door_unlocking_from_ui = '1' if door_lock_toggle_post == 'on' else '0'
            RelayStatus_obj.user_action = '1'
            RelayStatus_obj.save()

        # 🔹 Fan temperature setting form
        elif form_type == 'fan_temp_form':
            if all(k in request.POST for k in ['fan1_temp', 'fan2_temp', 'fan3_temp']):
                fan_obj = FanTemperatureSetting.objects.get(DeviceID=DeviceID)
                fan_obj.Temperature_1 = float(request.POST['fan1_temp'])
                fan_obj.Temperature_2 = float(request.POST['fan2_temp'])
                fan_obj.Temperature_3 = float(request.POST['fan3_temp'])
                fan_obj.save()

        return redirect('dashboard', DeviceID=DeviceID)
        
    master_key_last_photo = door_master_key(DeviceID)
    if master_key_last_photo:
        master_key_last_photo_date = master_key_last_photo[6:14]
        master_key_last_photo_time = master_key_last_photo[15:21]

        mk_formatted_date = f"{master_key_last_photo_date[:4]}-{master_key_last_photo_date[4:6]}-{master_key_last_photo_date[6:]}"
        mk_formatted_time = f"{master_key_last_photo_time[:2]}:{master_key_last_photo_time[2:4]}:{master_key_last_photo_time[4:]}"
        
        # Combine date and time
        master_key_last_photo_datetime = f"{mk_formatted_date} {mk_formatted_time}"
    else:
        master_key_last_photo_datetime = None


    if livedata_ins.access_control_battery_soc:
        access_control_battery_soc_in_percentage = round((float(livedata_ins.access_control_battery_soc))*100/8.4,2)
    else:
        access_control_battery_soc_in_percentage = 'N/A'

    try:
        if 0 < float(livedata_ins.rack_temperature_sensor) < 99:
            Temperature_Fail_bit = '0'
        else:
            Temperature_Fail_bit = '1'
    except:
        Temperature_Fail_bit = '0'

    try:
        if float(livedata_ins.rack_temperature_sensor) > 60:
            high_temp_bit = '1'
        else:
            high_temp_bit = '0'
    except:
        high_temp_bit = '0'

    latest_device_photo_path = get_latest_device_photo_filename(DeviceID)
    try:
        datetime_str_photo = latest_device_photo_path.split('_')[-1].replace('.jpg', '')
        dt = datetime.strptime(datetime_str_photo, '%Y%m%d-%H%M%S')
        latest_device_photo_path_datetime = dt.strftime('%Y-%m-%d %H:%M:%S')
    except:
        latest_device_photo_path_datetime = ""

    # Create a context dictionary with all the required data
    context = {
        'DeviceID' : livedata_ins.DeviceID,
        'datetime' : datetimee,
        'leakage_sensor' : livedata_ins.leakage_sensor,
        'rack_temperature_sensor' : livedata_ins.rack_temperature_sensor,
        'ambient_temperature_sensor' : livedata_ins.ambient_temperature_sensor,
        'smoke_sensor' : livedata_ins.smoke_sensor,
        'ath_humidity_sensor' : livedata_ins.ath_humidity_sensor,
        'ath_temperature_sensor' : livedata_ins.ath_temperature_sensor,
        'door_sensor' : livedata_ins.door_sensor,
        'door_lock_sensor' : livedata_ins.door_lock_sensor,
        'fan_relay_status' : livedata_ins.fan_relay_status,
        'fan_feedback' : livedata_ins.fan_feedback,
        'relay_auxillary' : livedata_ins.relay_auxillary,

        'low_battery_time' : livedata_ins.low_battery_time,
        'input_voltage' : livedata_ins.input_voltage,
        'output_voltage' : livedata_ins.output_voltage,

        
        'system_voltage' : livedata_ins.system_voltage,
        'system_load' : livedata_ins.system_load,
        'MBD' : livedata_ins.MBD,
        'BatteryInstantCapacity' : livedata_ins.BatteryInstantCapacity,
        'SOC' : livedata_ins.SOC,
        'TotalBatteryCurrent' : livedata_ins.TotalBatteryCurrent,
        'NumberOfModulus' : livedata_ins.NumberOfModulus,
        'ModulesCellVoltage' : livedata_ins.ModulesCellVoltage,
        'ChargeOverCurrentL1' : livedata_ins.ChargeOverCurrentL1,
        'NumberOfSPVPanels' : livedata_ins.NumberOfSPVPanels,
        'RatingOfSPVPanels' : livedata_ins.RatingOfSPVPanels,
        'NumberOfPanelsConnected' : livedata_ins.NumberOfPanelsConnected,
        'NumberOfFaultyPanels' : livedata_ins.NumberOfFaultyPanels,

        'DCPP_MonitoringParameters' : f"System Voltage-{int(float(livedata_ins.system_voltage))}.00 V, System Load-{int(float(livedata_ins.system_load))}.00 W ",
        'DCPP_Urgent_Alarm' : "Mains on battery discharge",
        
        'LithiumSysDetails' : f"NumberOfModules-{livedata_ins.NumberOfModulus} Nos",
        'Lithium_monitoringParameters' : f"BatteryInstantCapacity-25 AH, SOC-{float(livedata_ins.SOC)/100:.2f}%, TotalBatteryCurrent-{livedata_ins.TotalBatteryCurrent} A",
        'Lithium_Urgent_Alarm' : f"ModulesCellVoltage-2.74 V",
        'Lithium_Non_Urgent_Alarm' : f"ChargeOverCurrentL1-{int(float(livedata_ins.ChargeOverCurrentL1))}.00 A",
        
        'SPVSysDetails' : f"NumberOfSPVPanels-{livedata_ins.NumberOfSPVPanels} Nos, RatingOfSPVPanels-{livedata_ins.RatingOfSPVPanels} W, NumberOfPanelsConnected-{livedata_ins.NumberOfPanelsConnected} Nos, NumberOfFaultyPanels-{livedata_ins.NumberOfFaultyPanels} Nos",

        'accessdetails_ins': accessdetails_list,
        'user_images': user_images_context,
        'relay1_status':relay1_status,
        'relay2_status':relay2_status,
        'door_unlock_reset_status_web':door_unlock_reset_status,
        'master_key_lock_open':master_key_lock_open,
        'wrong_password_system_locked':wrong_password_system_locked,
        'wrong_password_count':livedata_ins.wrong_password_count,
        'master_key_last_photo': master_key_last_photo,
        'master_key_last_photo_datetime':master_key_last_photo_datetime,

        'access_control_battery_soc_in_voltage' : livedata_ins.access_control_battery_soc,

        'access_control_battery_soc' : access_control_battery_soc_in_percentage,
        'poweroff_accessed_userpwd' : livedata_ins.poweroff_accessed_userpwd,

        'Water_Leak_voltage' : livedata_ins.Water_Leak_voltage,
        'Water_Leak_voltage_status' : livedata_ins.Water_Leak_voltage_status,

        'extracting_inv_serial_num_ascii' : livedata_ins.extracting_inv_serial_num_ascii,
        'extracting_inv_status_decimal' : livedata_ins.extracting_inv_status_decimal,
        'extracting_inv_ac_op_voltage_decimal' : livedata_ins.extracting_inv_ac_op_voltage_decimal,
        'extracting_current_decimal' : livedata_ins.extracting_current_decimal,
        'extracting_dc_ip_voltage_decimal' : livedata_ins.extracting_dc_ip_voltage_decimal,
        'extracting_temp_decimal' : livedata_ins.extracting_temp_decimal,

        'Temperature_Fail_bit' :Temperature_Fail_bit,
        'high_temp_bit':high_temp_bit,

        'Batterydata_battery_current_decimal_final' : livedata_ins.Batterydata_battery_current_decimal_final,
        'Batterydata_battery_voltage_decimal_final' : livedata_ins.Batterydata_battery_voltage_decimal_final,
        'Batterydata_Battery_soc_decimal_final' : livedata_ins.Batterydata_Battery_soc_decimal_final,
        'Batterydata_battery_soh_decimal_final' : livedata_ins.Batterydata_battery_soh_decimal_final,
        'Batterydata_cell_min_voltage_decimal_final' : livedata_ins.Batterydata_cell_min_voltage_decimal_final,
        'Batterydata_cell_max_volatge_decimal_final' : livedata_ins.Batterydata_cell_max_volatge_decimal_final,
        'Batterydata_cell_max_temp_decimal_final' : livedata_ins.Batterydata_cell_max_temp_decimal_final,
        'Batterydata_cycles_count_decimal_final' : livedata_ins.Batterydata_cycles_count_decimal_final,
        'Batterydata_Total_battery_capcity_decimal_final' : livedata_ins.Batterydata_Total_battery_capcity_decimal_final,

        'latest_device_photo_path':latest_device_photo_path,
        'latest_device_photo_path_datetime':latest_device_photo_path_datetime,

        'temp_1':FanTemperatureSetting_ins.Temperature_1,
        'temp_2':FanTemperatureSetting_ins.Temperature_2,
        'temp_3':FanTemperatureSetting_ins.Temperature_3,

        'Door_unlocking_from_ui' : RelayStatus_obj.Door_unlocking_from_ui,
        'Door_unlocking_from_ui_user_action' : RelayStatus_obj.user_action,
    }

    # Pass the context dictionary directly to the render function
    return render(request, 'new_dashboard.html', context)

#+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

@login_required(login_url='login')
def dashboard_api(request, DeviceID):
    # Fetch the instance of LiveData based on DeviceID
    livedata_ins = LiveData.objects.get(DeviceID=DeviceID)
    FanTemperatureSetting_ins = FanTemperatureSetting.objects.get(DeviceID=DeviceID)

    accessdetails_ins = AccessDetails.objects.filter(DeviceID=DeviceID)
    accessdetails_list = []
    
    
    # Loop through accessdetails_ins and convert datetime fields to string
    for access in accessdetails_ins:
        # Fetch the user photo directory path from LoginDetails based on user_id
        user_photo = None
        try:
            login_details = LoginDetails.objects.get(user_id=access.user_id,DeviceID=DeviceID)
            user_photo = login_details.user_photo_dir  # Path to user's photo
        except LoginDetails.DoesNotExist:
            user_photo = 'Photo not available'  # Handle case where no matching user is found

        # Prepare access dictionary with all details including user_photo
        access_dict = {
            'id': access.id,
            'user_id': access.user_id,
            'user_photo': user_photo,  # Include the user photo path
            'login_datetime': access.login_datetime.strftime('%Y-%m-%d %H:%M:%S'),  # Convert login datetime to string format

            # Handle logout datetime if it exists; otherwise, provide default text
            'logout_datetime': access.logout_datetime.strftime('%Y-%m-%d %H:%M:%S') if access.logout_datetime else 'Not logged out'
        }

        # Append each access detail dictionary to the list
        accessdetails_list.append(access_dict)
      
    # Format the datetime as a string (if necessary)
    datetimee = livedata_ins.received_datetime.strftime('%Y-%m-%d %H:%M:%S')

    # Get the filtered images for the DeviceID
    img_dict = filter_device_images(DeviceID)

    # Initialize a dictionary to hold image context data by UserID
    user_images_context = {}

    # Loop through the img_dict and set 'first_image' and 'last_image' for each UserID
    for user_id, images in img_dict.items():
        # Determine first and last image based on the number of images available
        if len(images) == 1:
            first_image = images[0]
            last_image = images[0]
        elif len(images) == 0:
            first_image = None
            last_image = None
        else:
            first_image = images[0]
            last_image = images[-1]

        # Assign to the context dictionary under the UserID key
        user_images_context[user_id] = {
            'first_image': first_image,
            'last_image': last_image,

        }
    
    master_key_lock_open = livedata_ins.master_key_lock_open
    wrong_password_system_locked = livedata_ins.wrong_password_system_locked

    RelayStatus_obj = get_object_or_404(RelayStatus, DeviceID=DeviceID)
    DoorResetStatus_obj = get_object_or_404(DoorResetStatus, DeviceID=DeviceID)

    # Get the current statuses
    relay1_status = RelayStatus_obj.relay1_status
    relay2_status = RelayStatus_obj.relay2_status
    door_unlock_reset_status = DoorResetStatus_obj.DoorResetStatus

    if request.method == 'POST':

        form_type = request.POST.get('form_type')  # Check which form submitted

        # 🔹 Relay1 and Relay2 toggle form
        if form_type == 'relay_form':
            relay1_status_post = request.POST.get('DIn2toggleSwitch', 'off')
            RelayStatus_obj.relay1_status = '1' if relay1_status_post == 'on' else '0'

            relay2_status_post = request.POST.get('DIn3toggleSwitch', 'off')
            RelayStatus_obj.relay2_status = '1' if relay2_status_post == 'on' else '0'

            RelayStatus_obj.save()

        # 🔹 Door Unlock toggle form
        elif form_type == 'door_unlock_form':
            unlock_device_post = request.POST.get('DIn4toggleSwitch', 'off')
            DoorResetStatus_obj.DoorResetStatus = '1' if unlock_device_post == 'on' else '0'
            DoorResetStatus_obj.save()

        elif form_type == 'door_locked_toggle':
            door_lock_toggle_post = request.POST.get('door_locked_toggle', 'off')  # Get value of checkbox
            # Convert 'on' to '1', anything else (including missing) becomes '0'
            RelayStatus_obj.Door_unlocking_from_ui = '1' if door_lock_toggle_post == 'on' else '0'
            RelayStatus_obj.user_action = '1'
            RelayStatus_obj.save()

        # 🔹 Fan temperature setting form
        elif form_type == 'fan_temp_form':
            if all(k in request.POST for k in ['fan1_temp', 'fan2_temp', 'fan3_temp']):
                fan_obj = FanTemperatureSetting.objects.get(DeviceID=DeviceID)
                fan_obj.Temperature_1 = float(request.POST['fan1_temp'])
                fan_obj.Temperature_2 = float(request.POST['fan2_temp'])
                fan_obj.Temperature_3 = float(request.POST['fan3_temp'])
                fan_obj.save()

        return redirect('dashboard', DeviceID=DeviceID)
        
    master_key_last_photo = door_master_key(DeviceID)
    if master_key_last_photo:
        master_key_last_photo_date = master_key_last_photo[6:14]
        master_key_last_photo_time = master_key_last_photo[15:21]

        mk_formatted_date = f"{master_key_last_photo_date[:4]}-{master_key_last_photo_date[4:6]}-{master_key_last_photo_date[6:]}"
        mk_formatted_time = f"{master_key_last_photo_time[:2]}:{master_key_last_photo_time[2:4]}:{master_key_last_photo_time[4:]}"
        
        # Combine date and time
        master_key_last_photo_datetime = f"{mk_formatted_date} {mk_formatted_time}"
    else:
        master_key_last_photo_datetime = None


    if livedata_ins.access_control_battery_soc:
        access_control_battery_soc_in_percentage = round((float(livedata_ins.access_control_battery_soc))*100/8.4,2)
    else:
        access_control_battery_soc_in_percentage = 'N/A'


    try:
        if 0 < float(livedata_ins.rack_temperature_sensor) < 99:
            Temperature_Fail_bit = '0'
        else:
            Temperature_Fail_bit = '1'
    except:
        Temperature_Fail_bit = '0'

    try:
        if float(livedata_ins.rack_temperature_sensor) > 60:
            high_temp_bit = '1'
        else:
            high_temp_bit = '0'
    except:
        high_temp_bit = '0'

    latest_device_photo_path = get_latest_device_photo_filename(DeviceID)
    try:
        datetime_str_photo = latest_device_photo_path.split('_')[-1].replace('.jpg', '')
        dt = datetime.strptime(datetime_str_photo, '%Y%m%d-%H%M%S')
        latest_device_photo_path_datetime = dt.strftime('%Y-%m-%d %H:%M:%S')
    except:
        latest_device_photo_path_datetime = ""


    try:
        if float(livedata_ins.Batterydata_battery_voltage_decimal_final) >57:
            Batterydata_battery_voltage_decimal_final_bit = 1
        else:
            Batterydata_battery_voltage_decimal_final_bit = 0
    except:
        Batterydata_battery_voltage_decimal_final_bit = 0

    try:
        hups_upgrade_bit_obj = FirmwareUpgrade.objects.get(DeviceID=DeviceID)
        hups_upgrade_bit = hups_upgrade_bit_obj.fw_hups_bit
    except:
        hups_upgrade_bit = False

    # Create a context dictionary with all the required data
    context = {
        'DeviceID' : livedata_ins.DeviceID,
        'datetime' : datetimee,
        'leakage_sensor' : livedata_ins.leakage_sensor,
        'rack_temperature_sensor' : int(float(livedata_ins.rack_temperature_sensor)),
        'ambient_temperature_sensor' : int(float(livedata_ins.ambient_temperature_sensor)),
        'smoke_sensor' : livedata_ins.smoke_sensor,
        'ath_humidity_sensor' : int(float(livedata_ins.ath_humidity_sensor)),
        'ath_temperature_sensor' : livedata_ins.ath_temperature_sensor,
        'door_sensor' : livedata_ins.door_sensor,
        'door_lock_sensor' : livedata_ins.door_lock_sensor,
        'fan_relay_status' : livedata_ins.fan_relay_status,
        'fan_feedback' : livedata_ins.fan_feedback,
        'relay_auxillary' : livedata_ins.relay_auxillary,

        'low_battery_time' : livedata_ins.low_battery_time,
        'input_voltage' : livedata_ins.input_voltage,
        'output_voltage' : livedata_ins.output_voltage,

        'system_voltage' : livedata_ins.system_voltage,
        'system_load' : livedata_ins.system_load,
        'MBD' : livedata_ins.MBD,
        'BatteryInstantCapacity' : livedata_ins.BatteryInstantCapacity,
        'SOC' : livedata_ins.SOC,
        'TotalBatteryCurrent' : livedata_ins.TotalBatteryCurrent,
        'NumberOfModulus' : livedata_ins.NumberOfModulus,
        'ModulesCellVoltage' : livedata_ins.ModulesCellVoltage,
        'ChargeOverCurrentL1' : livedata_ins.ChargeOverCurrentL1,
        'NumberOfSPVPanels' : livedata_ins.NumberOfSPVPanels,
        'RatingOfSPVPanels' : livedata_ins.RatingOfSPVPanels,
        'NumberOfPanelsConnected' : livedata_ins.NumberOfPanelsConnected,
        'NumberOfFaultyPanels' : livedata_ins.NumberOfFaultyPanels,

        'DCPP_MonitoringParameters' : f"System Voltage-{int(float(livedata_ins.system_voltage))}.00 V, System Load-{int(float(livedata_ins.system_load))}.00 W ",
        'DCPP_Urgent_Alarm' : "Mains on battery discharge",
        
        'LithiumSysDetails' : f"NumberOfModules-{livedata_ins.NumberOfModulus} Nos",
        'Lithium_monitoringParameters' : f"BatteryInstantCapacity-25 AH, SOC-{float(livedata_ins.SOC)/100:.2f}%, TotalBatteryCurrent-{livedata_ins.TotalBatteryCurrent} A",
        'Lithium_Urgent_Alarm' : f"ModulesCellVoltage-2.74 V",
        'Lithium_Non_Urgent_Alarm' : f"ChargeOverCurrentL1-{int(float(livedata_ins.ChargeOverCurrentL1))}.00 A",
        
        'SPVSysDetails' : f"NumberOfSPVPanels-{livedata_ins.NumberOfSPVPanels} Nos, RatingOfSPVPanels-{livedata_ins.RatingOfSPVPanels} W, NumberOfPanelsConnected-{livedata_ins.NumberOfPanelsConnected} Nos, NumberOfFaultyPanels-{livedata_ins.NumberOfFaultyPanels} Nos",

        'accessdetails_ins': accessdetails_list,
        'user_images': user_images_context,
        'relay1_status':relay1_status,
        'relay2_status':relay2_status,
        'door_unlock_reset_status_web':door_unlock_reset_status,
        'master_key_lock_open':master_key_lock_open,
        'wrong_password_system_locked':wrong_password_system_locked,
        'wrong_password_count':livedata_ins.wrong_password_count,
        'master_key_last_photo': master_key_last_photo,
        'master_key_last_photo_datetime':master_key_last_photo_datetime,

        'access_control_battery_soc_in_voltage' : livedata_ins.access_control_battery_soc,

        'access_control_battery_soc' : access_control_battery_soc_in_percentage,
        'poweroff_accessed_userpwd' : livedata_ins.poweroff_accessed_userpwd,


        'Water_Leak_voltage' : livedata_ins.Water_Leak_voltage,
        'Water_Leak_voltage_status' : livedata_ins.Water_Leak_voltage_status,

        'extracting_inv_serial_num_ascii' : livedata_ins.extracting_inv_serial_num_ascii,
        'extracting_inv_status_decimal' : livedata_ins.extracting_inv_status_decimal,
        'extracting_inv_ac_op_voltage_decimal' : livedata_ins.extracting_inv_ac_op_voltage_decimal,
        'extracting_current_decimal' : livedata_ins.extracting_current_decimal,
        'extracting_dc_ip_voltage_decimal' : livedata_ins.extracting_dc_ip_voltage_decimal,
        'extracting_temp_decimal' : livedata_ins.extracting_temp_decimal,

        'Temperature_Fail_bit' :Temperature_Fail_bit,
        'high_temp_bit':high_temp_bit,

        'Batterydata_battery_current_decimal_final' : livedata_ins.Batterydata_battery_current_decimal_final,
        'Batterydata_battery_voltage_decimal_final' : livedata_ins.Batterydata_battery_voltage_decimal_final,
        'Batterydata_Battery_soc_decimal_final' : livedata_ins.Batterydata_Battery_soc_decimal_final,
        'Batterydata_battery_soh_decimal_final' : livedata_ins.Batterydata_battery_soh_decimal_final,
        'Batterydata_cell_min_voltage_decimal_final' : livedata_ins.Batterydata_cell_min_voltage_decimal_final,
        'Batterydata_cell_max_volatge_decimal_final' : livedata_ins.Batterydata_cell_max_volatge_decimal_final,
        'Batterydata_cell_max_temp_decimal_final' : livedata_ins.Batterydata_cell_max_temp_decimal_final,
        'Batterydata_cycles_count_decimal_final' : livedata_ins.Batterydata_cycles_count_decimal_final,
        'Batterydata_Total_battery_capcity_decimal_final' : livedata_ins.Batterydata_Total_battery_capcity_decimal_final,

        'latest_device_photo_path':latest_device_photo_path,
        'latest_device_photo_path_datetime':latest_device_photo_path_datetime,

        'temp_1':FanTemperatureSetting_ins.Temperature_1,
        'temp_2':FanTemperatureSetting_ins.Temperature_2,
        'temp_3':FanTemperatureSetting_ins.Temperature_3,


        'Door_unlocking_from_ui' : RelayStatus_obj.Door_unlocking_from_ui,
        'Door_unlocking_from_ui_user_action' : RelayStatus_obj.user_action,


        'Batterydata_battery_voltage_decimal_final_bit':Batterydata_battery_voltage_decimal_final_bit,

        'hups_upgrade_bit' : hups_upgrade_bit,
    }


    return JsonResponse(context)


#=======================================================================================================


@login_required(login_url='login')
def mapped(request):
    username = request.user.username
    ins = UserToDeviceMapping.objects.filter(username=username)
    return render(request ,'mapped.html', {'ins':ins})


#=====================================================================================


@login_required(login_url='login')
def userdevicemapping(request):
    if request.method == 'POST':
        form = UserToDeviceMappingForm(request.POST)
        if form.is_valid():
            # Retrieve user_id and split DeviceID field by commas
            username = form.cleaned_data['username']
            device_ids = form.cleaned_data['DeviceID'].split(',')
            
            # Track whether any duplicates were found
            duplicate_found = False

            for device_id in device_ids:
                device_id = device_id.strip()  # Remove any extra whitespace

                # Check if a mapping with this user_id and device_id already exists
                if not UserToDeviceMapping.objects.filter(username=username.username, DeviceID=device_id).exists():
                    # Create new mapping only if it doesn't already exist
                    UserToDeviceMapping.objects.create(username=username.username, DeviceID=device_id)
                else:
                    # If a duplicate is found, set flag to True and skip the insertion
                    duplicate_found = True

            # Display appropriate success message
            if duplicate_found:
                messages.warning(request, "Some device mappings already existed and were not duplicated.")
            else:
                messages.success(request, "Devices mapped to user successfully!")
            
            return redirect('userdevicemapping')  # Replace with the URL name for the list view
    else:
        form = UserToDeviceMappingForm()

    return render(request, 'userdevicemapping.html', {'form': form})


#=====================================================================================

@login_required(login_url='login')
def siteSettings(request):

    logged_user = request.user.username

    if request.user.is_staff:
        site_settings_data = SiteSettings.objects.all()

        port_mappings = SensorConfig.objects.all()

    else:
        # Step 1: Retrieve DeviceIDs from UserToDeviceMapping where user_id matches the logged user
        mapped_device_ids = UserToDeviceMapping.objects.filter(username=logged_user).values_list('DeviceID', flat=True)

        # Retrieve all data from the DeviceLocation model
        site_settings_data = SiteSettings.objects.filter(DeviceID__in=mapped_device_ids)

        port_mappings = SensorConfig.objects.filter(DeviceID__in=mapped_device_ids)

    # Prepare the data as a list of dictionaries
    data = []
    for port_mapping in port_mappings:
        data.append({
            'DeviceID': port_mapping.DeviceID,
            'leakage_sensor': port_mapping.leakage_sensor,
            'rack_temperature_sensor': port_mapping.rack_temperature_sensor,
            'ambient_temperature_sensor': port_mapping.ambient_temperature_sensor,
            'smoke_sensor': port_mapping.smoke_sensor,
            'ath_humidity_sensor': port_mapping.ath_humidity_sensor,
            'ath_temperature_sensor': port_mapping.ath_temperature_sensor,
            'door_sensor': port_mapping.door_sensor,
            'door_lock_sensor': port_mapping.door_lock_sensor,
            'fan_relay_status': port_mapping.fan_relay_status,
            'fan_feedback': port_mapping.fan_feedback,
            'relay_auxillary': port_mapping.relay_auxillary,
        })

    data_json = json.dumps(data)

    
    context = {
        'site_settings_data': site_settings_data,
        'data_json' : data_json
    }
    
    return render(request, 'siteSettings.html', context)


#=====================================================================================


@login_required(login_url='login')
def edit_device(request, DeviceID):
    # Retrieve the DeviceLocation and SensorConfig instances to be edited
    device = get_object_or_404(SiteSettings, DeviceID=DeviceID)
    port_mapping = get_object_or_404(SensorConfig, DeviceID=DeviceID)

    # Check if the form is submitted (POST request)
    if request.method == 'POST':
        # Update the device location fields
        device.SiteName = request.POST.get('SiteName')
        device.Latitude = request.POST.get('Latitude')
        device.Longitude = request.POST.get('Longitude')
        device.host_name = request.POST.get('host_name')
        device.Ip_addr = request.POST.get('Ip_addr')
        device.Subnet = request.POST.get('Subnet')
        device.Default_gateway = request.POST.get('Default_gateway')
        
        device.save()

        # Update the SensorConfig fields (Humidity, Rack_temp, etc.)
        # Convert the 'on' value to True, otherwise False
        port_mapping.leakage_sensor = request.POST.get('DIn1toggleSwitch', 'off') == 'on'
        port_mapping.rack_temperature_sensor = request.POST.get('DIn2toggleSwitch', 'off') == 'on'
        port_mapping.ambient_temperature_sensor = request.POST.get('DIn3toggleSwitch', 'off') == 'on'
        port_mapping.smoke_sensor = request.POST.get('DIn4toggleSwitch', 'off') == 'on'
        port_mapping.ath_humidity_sensor = request.POST.get('DIn5toggleSwitch', 'off') == 'on'
        port_mapping.ath_temperature_sensor = request.POST.get('DIn6toggleSwitch', 'off') == 'on'
        port_mapping.door_sensor = request.POST.get('DIn7toggleSwitch', 'off') == 'on'
        port_mapping.door_lock_sensor = request.POST.get('DIn8toggleSwitch', 'off') == 'on'
        port_mapping.fan_relay_status = request.POST.get('DIn9toggleSwitch', 'off') == 'on'
        port_mapping.fan_feedback = request.POST.get('DIn10toggleSwitch', 'off') == 'on'
        port_mapping.relay_auxillary = request.POST.get('DIn11toggleSwitch', 'off') == 'on'

        port_mapping.rack_temperature_sensor_high_threshold = request.POST.get('rack_temperature_sensor_high_threshold')
        port_mapping.rack_temperature_sensor_low_threshold = request.POST.get('rack_temperature_sensor_low_threshold')

        port_mapping.ambient_temperature_sensor_high_threshold = request.POST.get('ambient_temperature_sensor_high_threshold')
        port_mapping.ambient_temperature_sensor_low_threshold = request.POST.get('ambient_temperature_sensor_low_threshold')

        port_mapping.ath_humidity_sensor_high_threshold = request.POST.get('ath_humidity_sensor_high_threshold')
        port_mapping.ath_humidity_sensor_low_threshold = request.POST.get('ath_humidity_sensor_low_threshold')

        port_mapping.ath_temperature_sensor_high_threshold = request.POST.get('ath_temperature_sensor_high_threshold')
        port_mapping.ath_temperature_sensor_low_threshold = request.POST.get('ath_temperature_sensor_low_threshold')
        
        # Save the changes to port_mapping (SensorConfig) as well
        port_mapping.save()

        # Redirect back to site settings after saving changes
        return redirect('siteSettings')

    # If it's a GET request, render the edit form with existing data
    return render(request, 'editDevice.html', {
        'device': device,
        'port_mapping': port_mapping
    })


#=====================================================================================


@login_required(login_url='login')
def delete_device(request, DeviceID):

    # Retrieve the DeviceLocation instance to be deleted
    device_location = SiteSettings.objects.get(DeviceID=DeviceID)
    

    
    # Delete the DeviceLocation instance
    device_location.delete()
        
    # Redirect back to the site settings page
    return redirect('siteSettings')


#=====================================================================================

@login_required(login_url='login')
def login_details_list(request):
    login_details = LoginDetails.objects.all()  # Fetch all LoginDetails objects
    return render(request, 'login_details_list.html', {'login_details': login_details})


#=======================================================================================================


@login_required(login_url='login')
def edit_login_detail(request, user_id,DeviceID):
    # Get the specific login detail by ID
    login_detail = get_object_or_404(LoginDetails, user_id=user_id,DeviceID=DeviceID)
    
    if request.method == 'POST':
        # Extract new values from the form
        new_user_id = user_id
        new_username = request.POST['username']
        new_password = request.POST['password']
        # admin_privi = request.POST.get('admin_privilages', 'off')

        

        # Check if the new password already exists in another entry
        if LoginDetails.objects.filter(password=new_password,DeviceID=DeviceID).exclude(pk=login_detail.pk).exists():
            messages.error(request, 'Password already exists!')

        else:
            # If no conflicts, save the updated data
            login_detail.user_id = new_user_id
            login_detail.username = new_username
            login_detail.password = new_password
            login_detail.save()

            # user.first_name = new_username
            # user.set_password(new_password)  # Use set_password to hash the new password

            # # Update the is_staff column based on admin_privi
            # if admin_privi == 'on':
            #     user.is_staff = True
            # else:
            #     user.is_staff = False

            # # Save the updated user object
            # user.save()

            messages.success(request, 'Login details updated successfully!')
            return redirect('login_details_list')  # Redirect to list view after saving

    # Render the edit form with the existing login detail data and is_staff status
    context = {
        'login_detail': login_detail,
        # 'is_staff': user.is_staff,  # Pass is_staff status (1 or 0) to the template
    }
    return render(request, 'edit_login_detail.html', context)


#=======================================================================================================


@login_required(login_url='login')
def delete_login_detail(request, user_id,DeviceID):
    login_detail = get_object_or_404(LoginDetails, user_id=user_id,DeviceID=DeviceID)
    login_detail.delete()  # Delete the login detail
        
    return redirect('login_details_list')  # Redirect to the list view after deleting


#=======================================================================================================


# @login_required(login_url='login')
# def rack_temperature_events(request, DeviceID):
#     today = datetime.today().date()

#     # Calculate the date one month back
#     one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

#     # Format the dates as YYYY-MM-DD for compatibility with the date input
#     default_from_date = one_month_back.strftime("%Y-%m-%d")
#     default_to_date = today.strftime("%Y-%m-%d")

#     from_date = default_from_date
#     to_date = default_to_date

#     error = None
#     transitions = []

#     try:
#         # Fetch threshold values for the given DeviceID
#         sensor_config = SensorConfig.objects.get(DeviceID=DeviceID)
#         high_threshold = float(sensor_config.rack_temperature_sensor_high_threshold)
#         low_threshold = float(sensor_config.rack_temperature_sensor_low_threshold)
#     except SensorConfig.DoesNotExist:
#         error = f"No configuration found for DeviceID {DeviceID}"
#         return render(request, 'rack_temp_report.html', {
#             'DeviceID': DeviceID,
#             'transitions': transitions,
#             'from_date': from_date,
#             'to_date': to_date,
#             'error': error,
#         })

#     if request.method == 'POST':
#         # Retrieve posted dates or use defaults
#         from_date = request.POST.get('from_date', default_from_date)
#         to_date = request.POST.get('to_date', default_to_date)

#         if not from_date or not to_date:
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Add one day to the to_date for inclusive range
#                 to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
#                 from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

#                 table_name = f'tbl_alarm_{DeviceID}'
#                 query = f"""
#                     SELECT datetime, rack_temp_sens 
#                     FROM {table_name}
#                     WHERE rack_temp_sens IS NOT NULL
#                     AND datetime BETWEEN %s AND %s
#                     ORDER BY datetime
#                 """

# #                 with connection.cursor() as cursor:
# #                     cursor.execute(query, [from_date_parsed, to_date_parsed])
# #                     results = cursor.fetchall()

#                     previous_value = None
#                     high_start_time = None
#                     low_start_time = None

#                     for datetimee, rack_temp in results:
#                         temp = float(rack_temp)

#                         # High threshold exceeded
#                         if temp > high_threshold:
#                             if previous_value != "HIGH":
#                                 if high_start_time:
#                                     duration = datetimee - high_start_time
#                                     transitions.append(("High Threshold Exceeded", high_start_time, duration))
#                                 high_start_time = datetimee
#                                 transitions.append(("High Threshold Exceeded", datetimee, None))
#                                 previous_value = "HIGH"

#                         # Low threshold exceeded
#                         elif temp < low_threshold:
#                             if previous_value != "LOW":
#                                 if low_start_time:
#                                     duration = datetimee - low_start_time
#                                     transitions.append(("Low Threshold Exceeded", low_start_time, duration))
#                                 low_start_time = datetimee
#                                 transitions.append(("Low Threshold Exceeded", datetimee, None))
#                                 previous_value = "LOW"

#                         # Back to normal
#                         else:
#                             if previous_value == "HIGH" and high_start_time:
#                                 duration = datetimee - high_start_time
#                                 transitions.append(("High Threshold Returned to Normal", datetimee, duration))
#                                 high_start_time = None

#                             if previous_value == "LOW" and low_start_time:
#                                 duration = datetimee - low_start_time
#                                 transitions.append(("Low Threshold Returned to Normal", datetimee, duration))
#                                 low_start_time = None

#                             previous_value = "NORMAL"

#             except Exception as e:
#                 error = str(e)

#     return render(request, 'rack_temp_report.html', {
#         'DeviceID': DeviceID,
#         'transitions': transitions,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error,
#     })


# @login_required(login_url='login')  # Require login to access this view
# def rack_temperature_events(request, DeviceID):

#     results = []  # Initialize results list to pass to template
#     error = None  # Initialize error message
#     to_date = datetime.now().date()  # Get today's date
#     from_date = to_date - timedelta(days=15)  # Subtract 15 days to get default from_date
#     from_date = from_date.strftime('%Y-%m-%d')  # Convert from_date to string format
#     to_date = to_date.strftime('%Y-%m-%d')      # Convert to_date to string format
#     context={}

#     if request.method == 'POST':  # Check if form is submitted via POST
#         from_date = request.POST.get('from_date')  # Get From Date from form
#         to_date = request.POST.get('to_date')  # Get To Date from form

#         if not from_date or not to_date:  # Validate both dates are provided
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Construct table name dynamically based on DeviceID
#                 table_name = f'tbl_alarm_{DeviceID}'
             
#                 # SQL query to fetch datetime and rack_temp_sens values in date range
#                 query = f"""
#                     SELECT datetime, rack_temp_sens 
#                     FROM {table_name}
#                     WHERE rack_temp_sens IS NOT NULL
#                     AND DATE(datetime) BETWEEN %s AND %s
#                     ORDER BY DATE(datetime)
#                 """

#                 with connection.cursor() as cursor:  # Open DB cursor
#                     cursor.execute(query, [from_date, to_date])  # Execute query with params
#                     results = cursor.fetchall()  # Fetch all matching records
   
#             except Exception as e:
#                 error = f"Error occurred: {e}"  # Catch and display query errors

#     context = {
#         'DeviceID': DeviceID,
#         'results': results,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error}   

#     # Render template with all required data
#     return render(request, 'rack_temp_report.html',context)



@login_required(login_url='login')  # This view requires user to be logged in
def rack_temperature_events(request, DeviceID):

    results = []  # Empty list to hold final paginated records
    error = None  # Variable to hold error message if any occurs

    to_date = datetime.now().date()  # Get today’s date
    from_date = to_date - timedelta(days=4)  # Default from_date is 15 days before today

    # Convert both dates to string in 'YYYY-MM-DD' format for use in query and HTML input fields
    from_date = from_date.strftime('%Y-%m-%d')
    to_date = to_date.strftime('%Y-%m-%d')

    # Check if user submitted the form via POST
    if request.method == 'POST':
        from_date = request.POST.get('from_date')  # Get value from form input
        to_date = request.POST.get('to_date')      # Get value from form input

        # Check if both dates were entered
        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            try:
                # Dynamically construct the database table name using the DeviceID
                table_name = f'tbl_alarm_{DeviceID}'

                # Write a raw SQL query to get datetime and temperature where available
                query = f"""
                    SELECT 
                        datetime, 
                        CAST(FLOOR(CAST(rack_temp_sens AS DECIMAL(5,2))) AS CHAR) AS rack_temp_sens
                    FROM {table_name}
                    WHERE rack_temp_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

                # Open a cursor to run the query
                with connection.cursor() as cursor:
                    # Execute the query with date range as parameters
                    cursor.execute(query, [from_date, to_date])

                    # Fetch all matching rows
                    all_rows = cursor.fetchall()

                    # Create Django paginator object, 50 rows per page
                    paginator = Paginator(all_rows, 50)

                    # Get the current page number from GET parameters, default to page 1
                    page_number = request.GET.get('page', 1)

                    # Fetch the appropriate page using Paginator
                    page_obj = paginator.get_page(page_number)

                    # Assign current page's data to results
                    results = page_obj

            except Exception as e:
                # Handle any error that occurs and show user-friendly message
                error = f"Error occurred: {e}"
    else:
        from_date = request.GET.get('from_date', from_date)
        to_date = request.GET.get('to_date', to_date)
        # If method is GET, we also want to paginate default data (last 15 days)
        try:
            table_name = f'tbl_alarm_{DeviceID}'
            query = f"""
                SELECT 
                        datetime, 
                        CAST(FLOOR(CAST(rack_temp_sens AS DECIMAL(5,2))) AS CHAR) AS rack_temp_sens
                    FROM {table_name}
                    WHERE rack_temp_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
            """
            with connection.cursor() as cursor:
                cursor.execute(query, [from_date, to_date])
                all_rows = cursor.fetchall()

                paginator = Paginator(all_rows, 50)
                page_number = request.GET.get('page', 1)
                page_obj = paginator.get_page(page_number)
                results = page_obj

        except Exception as e:
            error = f"Error occurred: {e}"


    # Build context dictionary to pass to template
    context = {
        'DeviceID': DeviceID,
        'results': results,  # Only the current page's records
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }

    # Render the HTML page with context
    return render(request, 'rack_temp_report.html', context)


@login_required(login_url='login')
def download_rack_temp_excel_fast(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel
        query = f"""
                SELECT 
                    datetime, 
                    CAST(FLOOR(CAST(rack_temp_sens AS DECIMAL(5,2))) AS CHAR) AS rack_temp_sens
                FROM {table_name}
                WHERE rack_temp_sens IS NOT NULL
                AND DATE(datetime) BETWEEN %s AND %s
                ORDER BY datetime DESC
            """

        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"RACK_TEMP_Logs_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)

#=======================================================================================================


# @login_required(login_url='login')
# def ambient_temperature_events(request, DeviceID):
#     today = datetime.today().date()

#     # Calculate the date one month back
#     one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

#     # Format the dates as YYYY-MM-DD for compatibility with the date input
#     default_from_date = one_month_back.strftime("%Y-%m-%d")
#     default_to_date = today.strftime("%Y-%m-%d")

#     from_date = default_from_date
#     to_date = default_to_date

#     error = None
#     transitions = []

#     try:
#         # Fetch threshold values for the given DeviceID
#         sensor_config = SensorConfig.objects.get(DeviceID=DeviceID)
#         high_threshold = float(sensor_config.ambient_temperature_sensor_high_threshold)
#         low_threshold = float(sensor_config.ambient_temperature_sensor_low_threshold)
#     except SensorConfig.DoesNotExist:
#         error = f"No configuration found for DeviceID {DeviceID}"
#         return render(request, 'ambient_temp_report.html', {
#             'DeviceID': DeviceID,
#             'transitions': transitions,
#             'from_date': from_date,
#             'to_date': to_date,
#             'error': error,
#         })

#     if request.method == 'POST':
#         # Retrieve posted dates or use defaults
#         from_date = request.POST.get('from_date', default_from_date)
#         to_date = request.POST.get('to_date', default_to_date)

#         if not from_date or not to_date:
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Add one day to the to_date for inclusive range
#                 to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
#                 from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

#                 table_name = f'tbl_alarm_{DeviceID}'
#                 query = f"""
#                     SELECT datetime, ambient_temp_sens 
#                     FROM {table_name}
#                     WHERE ambient_temp_sens IS NOT NULL
#                     AND datetime BETWEEN %s AND %s
#                     ORDER BY datetime
#                 """

#                 with connection.cursor() as cursor:
#                     cursor.execute(query, [from_date_parsed, to_date_parsed])
#                     results = cursor.fetchall()

#                     previous_value = None
#                     high_start_time = None
#                     low_start_time = None

#                     for datetimee, ambient_temp_sens in results:
#                         temp = float(ambient_temp_sens)

#                         # High threshold exceeded
#                         if temp > high_threshold:
#                             if previous_value != "HIGH":
#                                 if high_start_time:
#                                     duration = datetimee - high_start_time
#                                     transitions.append(("High Threshold Exceeded", high_start_time, duration))
#                                 high_start_time = datetimee
#                                 transitions.append(("High Threshold Exceeded", datetimee, None))
#                                 previous_value = "HIGH"

#                         # Low threshold exceeded
#                         elif temp < low_threshold:
#                             if previous_value != "LOW":
#                                 if low_start_time:
#                                     duration = datetimee - low_start_time
#                                     transitions.append(("Low Threshold Exceeded", low_start_time, duration))
#                                 low_start_time = datetimee
#                                 transitions.append(("Low Threshold Exceeded", datetimee, None))
#                                 previous_value = "LOW"

#                         # Back to normal
#                         else:
#                             if previous_value == "HIGH" and high_start_time:
#                                 duration = datetimee - high_start_time
#                                 transitions.append(("High Threshold Returned to Normal", datetimee, duration))
#                                 high_start_time = None

#                             if previous_value == "LOW" and low_start_time:
#                                 duration = datetimee - low_start_time
#                                 transitions.append(("Low Threshold Returned to Normal", datetimee, duration))
#                                 low_start_time = None

#                             previous_value = "NORMAL"

#             except Exception as e:
#                 error = str(e)

#     return render(request, 'ambient_temp_report.html', {
#         'DeviceID': DeviceID,
#         'transitions': transitions,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error,
#     })



@login_required(login_url='login')
def ambient_temperature_events(request, DeviceID):

    results = []  # Empty list to hold final paginated records
    error = None  # Variable to hold error message if any occurs

    to_date = datetime.now().date()  # Get today’s date
    from_date = to_date - timedelta(days=4)  # Default from_date is 15 days before today

    # Convert both dates to string in 'YYYY-MM-DD' format for use in query and HTML input fields
    from_date = from_date.strftime('%Y-%m-%d')
    to_date = to_date.strftime('%Y-%m-%d')

    # Check if user submitted the form via POST
    if request.method == 'POST':
        from_date = request.POST.get('from_date')  # Get value from form input
        to_date = request.POST.get('to_date')      # Get value from form input

        # Check if both dates were entered
        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            try:
                # Dynamically construct the database table name using the DeviceID
                table_name = f'tbl_alarm_{DeviceID}'

                # Write a raw SQL query to get datetime and temperature where available
                query = f"""
                    SELECT 
                        datetime, 
                        CAST(FLOOR(CAST(ambient_temp_sens AS DECIMAL(5,2))) AS CHAR) AS ambient_temp_sens
                    FROM {table_name}
                    WHERE ambient_temp_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

                # Open a cursor to run the query
                with connection.cursor() as cursor:
                    # Execute the query with date range as parameters
                    cursor.execute(query, [from_date, to_date])

                    # Fetch all matching rows
                    all_rows = cursor.fetchall()

                    # Create Django paginator object, 50 rows per page
                    paginator = Paginator(all_rows, 50)

                    # Get the current page number from GET parameters, default to page 1
                    page_number = request.GET.get('page', 1)

                    # Fetch the appropriate page using Paginator
                    page_obj = paginator.get_page(page_number)

                    # Assign current page's data to results
                    results = page_obj

            except Exception as e:
                # Handle any error that occurs and show user-friendly message
                error = f"Error occurred: {e}"
    else:
        from_date = request.GET.get('from_date', from_date)
        to_date = request.GET.get('to_date', to_date)
        # If method is GET, we also want to paginate default data (last 15 days)
        try:
            table_name = f'tbl_alarm_{DeviceID}'
            query = f"""
                SELECT 
                        datetime, 
                        CAST(FLOOR(CAST(ambient_temp_sens AS DECIMAL(5,2))) AS CHAR) AS ambient_temp_sens
                    FROM {table_name}
                    WHERE ambient_temp_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
            """
            with connection.cursor() as cursor:
                cursor.execute(query, [from_date, to_date])
                all_rows = cursor.fetchall()

                paginator = Paginator(all_rows, 50)
                page_number = request.GET.get('page', 1)
                page_obj = paginator.get_page(page_number)
                results = page_obj

        except Exception as e:
            error = f"Error occurred: {e}"


    # Build context dictionary to pass to template
    context = {
        'DeviceID': DeviceID,
        'results': results,  # Only the current page's records
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }

    return render(request, 'ambient_temp_report.html',context)


@login_required(login_url='login')
def download_ambient_temp_excel(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel
        query = f"""
                SELECT 
                        datetime, 
                        CAST(FLOOR(CAST(ambient_temp_sens AS DECIMAL(5,2))) AS CHAR) AS ambient_temp_sens
                    FROM {table_name}
                    WHERE ambient_temp_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
            """

        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"Ambient_Temp_Logs_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)


#=======================================================================================================


# @login_required(login_url='login')
# def ath_humidity_events(request, DeviceID):
#     today = datetime.today().date()

#     # Calculate the date one month back
#     one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

#     # Format the dates as YYYY-MM-DD for compatibility with the date input
#     default_from_date = one_month_back.strftime("%Y-%m-%d")
#     default_to_date = today.strftime("%Y-%m-%d")

#     from_date = default_from_date
#     to_date = default_to_date

#     error = None
#     transitions = []

#     try:
#         # Fetch threshold values for the given DeviceID
#         sensor_config = SensorConfig.objects.get(DeviceID=DeviceID)
#         high_threshold = float(sensor_config.ath_humidity_sensor_high_threshold)
#         low_threshold = float(sensor_config.ath_humidity_sensor_low_threshold)
#     except SensorConfig.DoesNotExist:
#         error = f"No configuration found for DeviceID {DeviceID}"
#         return render(request, 'ath_humi_report.html', {
#             'DeviceID': DeviceID,
#             'transitions': transitions,
#             'from_date': from_date,
#             'to_date': to_date,
#             'error': error,
#         })

#     if request.method == 'POST':
#         # Retrieve posted dates or use defaults
#         from_date = request.POST.get('from_date', default_from_date)
#         to_date = request.POST.get('to_date', default_to_date)

#         if not from_date or not to_date:
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Add one day to the to_date for inclusive range
#                 to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
#                 from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

#                 table_name = f'tbl_alarm_{DeviceID}'
#                 query = f"""
#                     SELECT datetime, ath_humi_sens 
#                     FROM {table_name}
#                     WHERE ath_humi_sens IS NOT NULL
#                     AND datetime BETWEEN %s AND %s
#                     ORDER BY datetime
#                 """

#                 with connection.cursor() as cursor:
#                     cursor.execute(query, [from_date_parsed, to_date_parsed])
#                     results = cursor.fetchall()

#                     previous_value = None
#                     high_start_time = None
#                     low_start_time = None

#                     for datetimee, ath_humi_sens in results:
#                         temp = float(ath_humi_sens)

#                         # High threshold exceeded
#                         if temp > high_threshold:
#                             if previous_value != "HIGH":
#                                 if high_start_time:
#                                     duration = datetimee - high_start_time
#                                     transitions.append(("High Threshold Exceeded", high_start_time, duration))
#                                 high_start_time = datetimee
#                                 transitions.append(("High Threshold Exceeded", datetimee, None))
#                                 previous_value = "HIGH"

#                         # Low threshold exceeded
#                         elif temp < low_threshold:
#                             if previous_value != "LOW":
#                                 if low_start_time:
#                                     duration = datetimee - low_start_time
#                                     transitions.append(("Low Threshold Exceeded", low_start_time, duration))
#                                 low_start_time = datetimee
#                                 transitions.append(("Low Threshold Exceeded", datetimee, None))
#                                 previous_value = "LOW"

#                         # Back to normal
#                         else:
#                             if previous_value == "HIGH" and high_start_time:
#                                 duration = datetimee - high_start_time
#                                 transitions.append(("High Threshold Returned to Normal", datetimee, duration))
#                                 high_start_time = None

#                             if previous_value == "LOW" and low_start_time:
#                                 duration = datetimee - low_start_time
#                                 transitions.append(("Low Threshold Returned to Normal", datetimee, duration))
#                                 low_start_time = None

#                             previous_value = "NORMAL"

#             except Exception as e:
#                 error = str(e)

#     return render(request, 'ath_humi_report.html', {
#         'DeviceID': DeviceID,
#         'transitions': transitions,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error,
#     })


@login_required(login_url='login')
def ath_humidity_events(request, DeviceID):

    results = []  # Empty list to hold final paginated records
    error = None  # Variable to hold error message if any occurs

    to_date = datetime.now().date()  # Get today’s date
    from_date = to_date - timedelta(days=4)  # Default from_date is 15 days before today

    # Convert both dates to string in 'YYYY-MM-DD' format for use in query and HTML input fields
    from_date = from_date.strftime('%Y-%m-%d')
    to_date = to_date.strftime('%Y-%m-%d')

    # Check if user submitted the form via POST
    if request.method == 'POST':
        from_date = request.POST.get('from_date')  # Get value from form input
        to_date = request.POST.get('to_date')      # Get value from form input

        # Check if both dates were entered
        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            try:
                # Dynamically construct the database table name using the DeviceID
                table_name = f'tbl_alarm_{DeviceID}'

                # Write a raw SQL query to get datetime and temperature where available
                query = f"""
                    SELECT 
                        datetime, 
                        CAST(FLOOR(CAST(ath_humi_sens AS DECIMAL(5,2))) AS CHAR) AS ath_humi_sens
                    FROM {table_name}
                    WHERE ath_humi_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

                # Open a cursor to run the query
                with connection.cursor() as cursor:
                    # Execute the query with date range as parameters
                    cursor.execute(query, [from_date, to_date])

                    # Fetch all matching rows
                    all_rows = cursor.fetchall()

                    # Create Django paginator object, 50 rows per page
                    paginator = Paginator(all_rows, 50)

                    # Get the current page number from GET parameters, default to page 1
                    page_number = request.GET.get('page', 1)

                    # Fetch the appropriate page using Paginator
                    page_obj = paginator.get_page(page_number)

                    # Assign current page's data to results
                    results = page_obj

            except Exception as e:
                # Handle any error that occurs and show user-friendly message
                error = f"Error occurred: {e}"
    else:
        from_date = request.GET.get('from_date', from_date)
        to_date = request.GET.get('to_date', to_date)
        # If method is GET, we also want to paginate default data (last 15 days)
        try:
            table_name = f'tbl_alarm_{DeviceID}'
            query = f"""
                    SELECT 
                        datetime, 
                        CAST(FLOOR(CAST(ath_humi_sens AS DECIMAL(5,2))) AS CHAR) AS ath_humi_sens
                    FROM {table_name}
                    WHERE ath_humi_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """
            with connection.cursor() as cursor:
                cursor.execute(query, [from_date, to_date])
                all_rows = cursor.fetchall()

                paginator = Paginator(all_rows, 50)
                page_number = request.GET.get('page', 1)
                page_obj = paginator.get_page(page_number)
                results = page_obj

        except Exception as e:
            error = f"Error occurred: {e}"


    # Build context dictionary to pass to template
    context = {
        'DeviceID': DeviceID,
        'results': results,  # Only the current page's records
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }


    return render(request, 'ath_humi_report.html',context)


@login_required(login_url='login')
def download_humi_sens_excel(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel
        query = f"""
                    SELECT 
                        datetime, 
                        CAST(FLOOR(CAST(ath_humi_sens AS DECIMAL(5,2))) AS CHAR) AS ath_humi_sens
                    FROM {table_name}
                    WHERE ath_humi_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"Humidity_Logs_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)


#=======================================================================================================


@login_required(login_url='login')
def ath_temperature_events(request, DeviceID):
    today = datetime.today().date()

    # Calculate the date one month back
    one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

    # Format the dates as YYYY-MM-DD for compatibility with the date input
    default_from_date = one_month_back.strftime("%Y-%m-%d")
    default_to_date = today.strftime("%Y-%m-%d")

    from_date = default_from_date
    to_date = default_to_date

    error = None
    transitions = []

    try:
        # Fetch threshold values for the given DeviceID
        sensor_config = SensorConfig.objects.get(DeviceID=DeviceID)
        high_threshold = float(sensor_config.ath_temperature_sensor_high_threshold)
        low_threshold = float(sensor_config.ath_temperature_sensor_low_threshold)
    except SensorConfig.DoesNotExist:
        error = f"No configuration found for DeviceID {DeviceID}"
        return render(request, 'ath_temp_report.html', {
            'DeviceID': DeviceID,
            'transitions': transitions,
            'from_date': from_date,
            'to_date': to_date,
            'error': error,
        })

    if request.method == 'POST':
        # Retrieve posted dates or use defaults
        from_date = request.POST.get('from_date', default_from_date)
        to_date = request.POST.get('to_date', default_to_date)

        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            try:
                # Add one day to the to_date for inclusive range
                to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
                from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

                table_name = f'tbl_alarm_{DeviceID}'
                query = f"""
                    SELECT datetime, ath_temp_sens 
                    FROM {table_name}
                    WHERE ath_temp_sens IS NOT NULL
                    AND datetime BETWEEN %s AND %s
                    ORDER BY datetime
                """

                with connection.cursor() as cursor:
                    cursor.execute(query, [from_date_parsed, to_date_parsed])
                    results = cursor.fetchall()

                    previous_value = None
                    high_start_time = None
                    low_start_time = None

                    for datetimee, ath_temp_sens in results:
                        temp = float(ath_temp_sens)

                        # High threshold exceeded
                        if temp > high_threshold:
                            if previous_value != "HIGH":
                                if high_start_time:
                                    duration = datetimee - high_start_time
                                    transitions.append(("High Threshold Exceeded", high_start_time, duration))
                                high_start_time = datetimee
                                transitions.append(("High Threshold Exceeded", datetimee, None))
                                previous_value = "HIGH"

                        # Low threshold exceeded
                        elif temp < low_threshold:
                            if previous_value != "LOW":
                                if low_start_time:
                                    duration = datetimee - low_start_time
                                    transitions.append(("Low Threshold Exceeded", low_start_time, duration))
                                low_start_time = datetimee
                                transitions.append(("Low Threshold Exceeded", datetimee, None))
                                previous_value = "LOW"

                        # Back to normal
                        else:
                            if previous_value == "HIGH" and high_start_time:
                                duration = datetimee - high_start_time
                                transitions.append(("High Threshold Returned to Normal", datetimee, duration))
                                high_start_time = None

                            if previous_value == "LOW" and low_start_time:
                                duration = datetimee - low_start_time
                                transitions.append(("Low Threshold Returned to Normal", datetimee, duration))
                                low_start_time = None

                            previous_value = "NORMAL"

            except Exception as e:
                error = str(e)

    return render(request, 'ath_temp_report.html', {
        'DeviceID': DeviceID,
        'transitions': transitions,
        'from_date': from_date,
        'to_date': to_date,
        'error': error,
    })


#=======================================================================================================


# @login_required(login_url='login')
# def smoke_sensor_events(request, DeviceID):
#     today = datetime.today().date()

#     # Calculate the date one month back
#     one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

#     # Format the dates as YYYY-MM-DD for compatibility with the date input
#     from_date = one_month_back.strftime("%Y-%m-%d")
#     to_date = today.strftime("%Y-%m-%d")
    
#     error = None
#     transitions = []

#     if request.method == 'POST':
#         # Retrieve posted dates
#         from_date = request.POST.get('from_date', from_date)
#         to_date = request.POST.get('to_date', to_date)

#         if not from_date or not to_date:
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Parse and process the dates
#                 to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
#                 from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

#                 table_name = f'tbl_alarm_{DeviceID}'
#                 query = f"""
#                     SELECT datetime, smoke_sens
#                     FROM {table_name}
#                     WHERE smoke_sens IS NOT NULL 
#                     AND datetime BETWEEN %s AND %s
#                     ORDER BY datetime
#                 """
                
#                 with connection.cursor() as cursor:
#                     cursor.execute(query, [from_date_parsed, to_date_parsed])
#                     results = cursor.fetchall()

#                     event_start_time = None  # To track when the sensor is triggered

#                     for datetimee, smoke_sens in results:
#                         status = int(smoke_sens)

#                         # Check for a transition to "1" (triggered)
#                         if status == 1 and event_start_time is None:
#                             event_start_time = datetimee
#                             transitions.append(("Smoke Sensor Triggered", datetimee, None))

#                         # Check for a transition back to "0" (normal)
#                         elif status == 0 and event_start_time is not None:
#                             duration = datetimee - event_start_time
#                             transitions.append(("Smoke Sensor Returned to Normal", datetimee, duration))
#                             event_start_time = None

#             except Exception as e:
#                 error = str(e)

#     return render(request, 'smoke_sensor_report.html', {
#         'DeviceID': DeviceID,
#         'transitions': transitions,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error,
#     })


@login_required(login_url='login')
def smoke_sensor_events(request, DeviceID):
    results = []
    error = None

    if request.method == 'POST':
        # Get user-submitted dates
        from_date = request.POST.get('from_date')
        to_date = request.POST.get('to_date')

        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            # Save dates in session for use during pagination
            request.session['from_date'] = from_date
            request.session['to_date'] = to_date
    else:
        # GET method — use session if available
        from_date = request.session.get('from_date')
        to_date = request.session.get('to_date')

        if not from_date or not to_date:
            # Default to last 15 days if session values missing
            to_date = datetime.now().date()
            from_date = to_date - timedelta(days=4)
            from_date = from_date.strftime('%Y-%m-%d')
            to_date = to_date.strftime('%Y-%m-%d')

    try:
        table_name = f'tbl_alarm_{DeviceID}'
        query = f"""
            SELECT datetime, smoke_sens 
            FROM {table_name}
            WHERE smoke_sens IS NOT NULL
            AND DATE(datetime) BETWEEN %s AND %s
            ORDER BY datetime DESC
        """
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            all_rows = cursor.fetchall()

            paginator = Paginator(all_rows, 50)
            page_number = request.GET.get('page', 1)
            page_obj = paginator.get_page(page_number)
            results = page_obj

    except Exception as e:
        error = f"Error occurred: {e}"

    context = {
        'DeviceID': DeviceID,
        'results': results,
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }

    return render(request, 'smoke_sensor_report.html', context)


@login_required(login_url='login')
def download_smoke_sens_excel(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel
        query = f"""
                    SELECT datetime,
                           CASE
                               WHEN smoke_sens = '0' THEN 'Healthy'
                               WHEN smoke_sens = '1' THEN 'Alarm'  
                               ELSE 'Unknown'                      
                           END AS smoke_status
                    FROM {table_name}
                    WHERE smoke_sens IS NOT NULL
                      AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"SMOKE_SENSOR_Logs_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)


#=======================================================================================================

#Flood sensor logs
# @login_required(login_url='login')
# def flood_sensor_events(request, DeviceID):
#     today = datetime.today().date()

#     # Calculate the date one month back
#     one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

#     # Format the dates as YYYY-MM-DD for compatibility with the date input
#     from_date = one_month_back.strftime("%Y-%m-%d")
#     to_date = today.strftime("%Y-%m-%d")
    
#     error = None
#     transitions = []

#     if request.method == 'POST':
#         # Retrieve posted dates
#         from_date = request.POST.get('from_date', from_date)
#         to_date = request.POST.get('to_date', to_date)

#         if not from_date or not to_date:
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Parse and process the dates
#                 to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
#                 from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

#                 table_name = f'tbl_alarm_{DeviceID}'
#                 query = f"""
#                     SELECT datetime, leakage_sens
#                     FROM {table_name}
#                     WHERE leakage_sens IS NOT NULL 
#                     AND datetime BETWEEN %s AND %s
#                     ORDER BY datetime
#                 """
                
#                 with connection.cursor() as cursor:
#                     cursor.execute(query, [from_date_parsed, to_date_parsed])
#                     results = cursor.fetchall()

#                     event_start_time = None  # To track when the sensor is triggered

#                     for datetimee, leakage_sens in results:
#                         status = int(leakage_sens)

#                         # Check for a transition to "1" (triggered)
#                         if status == 1 and event_start_time is None:
#                             event_start_time = datetimee
#                             transitions.append(("Flood Sensor Triggered", datetimee, None))

#                         # Check for a transition back to "0" (normal)
#                         elif status == 0 and event_start_time is not None:
#                             duration = datetimee - event_start_time
#                             transitions.append(("Flood Sensor Returned to Normal", datetimee, duration))
#                             event_start_time = None

#             except Exception as e:
#                 error = str(e)

#     return render(request, 'leakage_sensor_report.html', {
#         'DeviceID': DeviceID,
#         'transitions': transitions,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error,
#     })


@login_required(login_url='login')
def flood_sensor_events(request, DeviceID):
    results = []
    error = None

    if request.method == 'POST':
        # Get user-submitted dates
        from_date = request.POST.get('from_date')
        to_date = request.POST.get('to_date')

        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            # Save dates in session for use during pagination
            request.session['from_date'] = from_date
            request.session['to_date'] = to_date
    else:
        # GET method — use session if available
        from_date = request.session.get('from_date')
        to_date = request.session.get('to_date')

        if not from_date or not to_date:
            # Default to last 15 days if session values missing
            to_date = datetime.now().date()
            from_date = to_date - timedelta(days=4)
            from_date = from_date.strftime('%Y-%m-%d')
            to_date = to_date.strftime('%Y-%m-%d')

    try:
        table_name = f'tbl_alarm_{DeviceID}'
        query = f"""
                    SELECT datetime, leakage_sens 
                    FROM {table_name}
                    WHERE leakage_sens IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            all_rows = cursor.fetchall()

            paginator = Paginator(all_rows, 50)
            page_number = request.GET.get('page', 1)
            page_obj = paginator.get_page(page_number)
            results = page_obj

    except Exception as e:
        error = f"Error occurred: {e}"

    context = {
        'DeviceID': DeviceID,
        'results': results,
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }

    return render(request, 'leakage_sensor_report.html', context)


@login_required(login_url='login')
def download_flood_sens_excel(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel      
        query = f"""
                    SELECT datetime,
                           CASE
                               WHEN leakage_sens = '0' THEN 'Healthy'
                               WHEN leakage_sens = '1' THEN 'Alarm'  
                               ELSE 'Unknown'                      
                           END AS leakage_sens_status
                    FROM {table_name}
                    WHERE leakage_sens IS NOT NULL
                      AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"Flood_sensor_Logs_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)


#=======================================================================================================


#water_leakage_sensor_events
#Leakage sensor logs
# @login_required(login_url='login')
# def water_leakage_sensor_events(request, DeviceID):
#     today = datetime.today().date()

#     # Calculate the date one month back
#     one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

#     # Format the dates as YYYY-MM-DD for compatibility with the date input
#     from_date = one_month_back.strftime("%Y-%m-%d")
#     to_date = today.strftime("%Y-%m-%d")
    
#     error = None
#     transitions = []

#     if request.method == 'POST':
#         # Retrieve posted dates
#         from_date = request.POST.get('from_date', from_date)
#         to_date = request.POST.get('to_date', to_date)

#         if not from_date or not to_date:
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Parse and process the dates
#                 to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
#                 from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

#                 table_name = f'tbl_alarm_{DeviceID}'
#                 query = f"""
#                             SELECT datetime, leakage_sens
#                             FROM {table_name}
#                             WHERE Water_Leak_voltage_status IS NOT NULL 
#                             AND Water_Leak_voltage_status != ''
#                             AND datetime BETWEEN %s AND %s
#                             ORDER BY datetime
#                         """
                
#                 with connection.cursor() as cursor:
#                     cursor.execute(query, [from_date_parsed, to_date_parsed])
#                     results = cursor.fetchall()

#                     event_start_time = None  # To track when the sensor is triggered

#                     for datetimee, leakage_sens in results:
#                         status = int(leakage_sens)

#                         # Check for a transition to "1" (triggered)
#                         if status == 1 and event_start_time is None:
#                             event_start_time = datetimee
#                             transitions.append(("Leakage Sensor Triggered", datetimee, None))

#                         # Check for a transition back to "0" (normal)
#                         elif status == 0 and event_start_time is not None:
#                             duration = datetimee - event_start_time
#                             transitions.append(("Leakage Sensor Returned to Normal", datetimee, duration))
#                             event_start_time = None

#             except Exception as e:
#                 error = str(e)

#     return render(request, 'water_leakage_sensor_events.html', {
#         'DeviceID': DeviceID,
#         'transitions': transitions,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error,
#     })


@login_required(login_url='login')
def water_leakage_sensor_events(request, DeviceID):

    results = []  # Empty list to hold final paginated records
    error = None  # Variable to hold error message if any occurs

    to_date = datetime.now().date()  # Get today’s date
    from_date = to_date - timedelta(days=4)  # Default from_date is 15 days before today

    # Convert both dates to string in 'YYYY-MM-DD' format for use in query and HTML input fields
    from_date = from_date.strftime('%Y-%m-%d')
    to_date = to_date.strftime('%Y-%m-%d')

    # Check if user submitted the form via POST
    if request.method == 'POST':
        from_date = request.POST.get('from_date')  # Get value from form input
        to_date = request.POST.get('to_date')      # Get value from form input

        # Check if both dates were entered
        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            try:
                # Dynamically construct the database table name using the DeviceID
                table_name = f'tbl_alarm_{DeviceID}'

                # Write a raw SQL query to get datetime and temperature where available
                query = f"""
                    SELECT datetime, Water_Leak_voltage_status 
                    FROM {table_name}
                    WHERE Water_Leak_voltage_status IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

                # Open a cursor to run the query
                with connection.cursor() as cursor:
                    # Execute the query with date range as parameters
                    cursor.execute(query, [from_date, to_date])

                    # Fetch all matching rows
                    all_rows = cursor.fetchall()

                    # Create Django paginator object, 50 rows per page
                    paginator = Paginator(all_rows, 50)

                    # Get the current page number from GET parameters, default to page 1
                    page_number = request.GET.get('page', 1)

                    # Fetch the appropriate page using Paginator
                    page_obj = paginator.get_page(page_number)

                    # Assign current page's data to results
                    results = page_obj

            except Exception as e:
                # Handle any error that occurs and show user-friendly message
                error = f"Error occurred: {e}"
    else:
        from_date = request.GET.get('from_date', from_date)
        to_date = request.GET.get('to_date', to_date)
        # If method is GET, we also want to paginate default data (last 15 days)
        try:
            table_name = f'tbl_alarm_{DeviceID}'
            query = f"""
                    SELECT datetime, Water_Leak_voltage_status 
                    FROM {table_name}
                    WHERE Water_Leak_voltage_status IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """
            with connection.cursor() as cursor:
                cursor.execute(query, [from_date, to_date])
                all_rows = cursor.fetchall()

                paginator = Paginator(all_rows, 50)
                page_number = request.GET.get('page', 1)
                page_obj = paginator.get_page(page_number)
                results = page_obj

        except Exception as e:
            error = f"Error occurred: {e}"


    # Build context dictionary to pass to template
    context = {
        'DeviceID': DeviceID,
        'results': results,  # Only the current page's records
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }


    return render(request, 'water_leakage_sensor_events.html',context)


@login_required(login_url='login')
def download_water_leak_excel(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel
        
        query = f"""
                    SELECT datetime,
                           CASE
                               WHEN Water_Leak_voltage_status = '0' THEN 'Healthy'
                               WHEN Water_Leak_voltage_status = '1' THEN 'Alarm'  
                               ELSE 'Unknown'                      
                           END AS Water_Leak_voltage_status
                    FROM {table_name}
                    WHERE Water_Leak_voltage_status IS NOT NULL
                      AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """


        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"Water_leak_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)


#=======================================================================================================


# @login_required(login_url='login')
# def door_sensor_events(request, DeviceID):
#     today = datetime.today().date()

#     # Calculate the date one month back
#     one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

#     # Format the dates as YYYY-MM-DD for compatibility with the date input
#     from_date = one_month_back.strftime("%Y-%m-%d")
#     to_date = today.strftime("%Y-%m-%d")
    
#     error = None
#     transitions = []

#     if request.method == 'POST':
#         # Retrieve posted dates
#         from_date = request.POST.get('from_date', from_date)
#         to_date = request.POST.get('to_date', to_date)

#         if not from_date or not to_date:
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Parse and process the dates
#                 to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
#                 from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

#                 table_name = f'tbl_alarm_{DeviceID}'
#                 query = f"""
#                     SELECT datetime, door_sensor
#                     FROM {table_name}
#                     WHERE door_sensor IS NOT NULL 
#                     AND datetime BETWEEN %s AND %s
#                     ORDER BY datetime
#                 """
                
#                 with connection.cursor() as cursor:
#                     cursor.execute(query, [from_date_parsed, to_date_parsed])
#                     results = cursor.fetchall()

#                     event_start_time = None  # To track when the sensor is triggered

#                     for datetimee, door_sensor in results:
#                         status = int(door_sensor)

#                         # Check for a transition to "1" (triggered)
#                         if status == 1 and event_start_time is None:
#                             event_start_time = datetimee
#                             transitions.append(("Door Opened", datetimee, None))

#                         # Check for a transition back to "0" (normal)
#                         elif status == 0 and event_start_time is not None:
#                             duration = datetimee - event_start_time
#                             transitions.append(("Door Closed", datetimee, duration))
#                             event_start_time = None

#             except Exception as e:
#                 error = str(e)

#     return render(request, 'door_sensor_report.html', {
#         'DeviceID': DeviceID,
#         'transitions': transitions,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error,
#     })


@login_required(login_url='login')
def door_sensor_events(request, DeviceID):

    results = []  # Empty list to hold final paginated records
    error = None  # Variable to hold error message if any occurs

    to_date = datetime.now().date()  # Get today’s date
    from_date = to_date - timedelta(days=4)  # Default from_date is 15 days before today

    # Convert both dates to string in 'YYYY-MM-DD' format for use in query and HTML input fields
    from_date = from_date.strftime('%Y-%m-%d')
    to_date = to_date.strftime('%Y-%m-%d')

    # Check if user submitted the form via POST
    if request.method == 'POST':
        from_date = request.POST.get('from_date')  # Get value from form input
        to_date = request.POST.get('to_date')      # Get value from form input

        # Check if both dates were entered
        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            try:
                # Dynamically construct the database table name using the DeviceID
                table_name = f'tbl_alarm_{DeviceID}'

                # Write a raw SQL query to get datetime and temperature where available
                query = f"""
                    SELECT datetime, door_sensor 
                    FROM {table_name}
                    WHERE door_sensor IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

                # Open a cursor to run the query
                with connection.cursor() as cursor:
                    # Execute the query with date range as parameters
                    cursor.execute(query, [from_date, to_date])

                    # Fetch all matching rows
                    all_rows = cursor.fetchall()

                    # Create Django paginator object, 50 rows per page
                    paginator = Paginator(all_rows, 50)

                    # Get the current page number from GET parameters, default to page 1
                    page_number = request.GET.get('page', 1)

                    # Fetch the appropriate page using Paginator
                    page_obj = paginator.get_page(page_number)

                    # Assign current page's data to results
                    results = page_obj

            except Exception as e:
                # Handle any error that occurs and show user-friendly message
                error = f"Error occurred: {e}"
    else:
        from_date = request.GET.get('from_date', from_date)
        to_date = request.GET.get('to_date', to_date)
        # If method is GET, we also want to paginate default data (last 15 days)
        try:
            table_name = f'tbl_alarm_{DeviceID}'
            query = f"""
                    SELECT datetime, door_sensor 
                    FROM {table_name}
                    WHERE door_sensor IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """
            with connection.cursor() as cursor:
                cursor.execute(query, [from_date, to_date])
                all_rows = cursor.fetchall()

                paginator = Paginator(all_rows, 50)
                page_number = request.GET.get('page', 1)
                page_obj = paginator.get_page(page_number)
                results = page_obj

        except Exception as e:
            error = f"Error occurred: {e}"


    # Build context dictionary to pass to template
    context = {
        'DeviceID': DeviceID,
        'results': results,  # Only the current page's records
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }


    return render(request, 'door_sensor_report.html',context)

@login_required(login_url='login')
def download_door_sens_excel(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel
        query = f"""
                    SELECT datetime,
                           CASE
                               WHEN door_sensor = '0' THEN 'Close'
                               WHEN door_sensor = '1' THEN 'Open'  
                               ELSE 'Unknown'                      
                           END AS door_sensor
                    FROM {table_name}
                    WHERE door_sensor IS NOT NULL
                      AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"DOOR_SENSOR_Logs_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)


#=======================================================================================================


# @login_required(login_url='login')
# def door_blocking_logs(request, DeviceID):
#     today = datetime.today().date()

#     # Calculate the date one month back
#     one_month_back = today - timedelta(days=15)  # Approximate 1 month as 15 days for testing

#     # Format the dates as YYYY-MM-DD for compatibility with the date input
#     from_date = one_month_back.strftime("%Y-%m-%d")
#     to_date = today.strftime("%Y-%m-%d")
    
#     error = None
#     transitions = []

#     if request.method == 'POST':
#         # Retrieve posted dates
#         from_date = request.POST.get('from_date', from_date)
#         to_date = request.POST.get('to_date', to_date)

#         if not from_date or not to_date:
#             error = 'Please provide both From Date and To Date.'
#         else:
#             try:
#                 # Parse and process the dates
#                 to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
#                 from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

#                 table_name = f'tbl_alarm_{DeviceID}'
#                 query = f"""
#                     SELECT datetime, wrong_password_system_locked
#                     FROM {table_name}
#                     WHERE wrong_password_system_locked IS NOT NULL 
#                     AND datetime BETWEEN %s AND %s
#                     ORDER BY datetime
#                 """
                
#                 with connection.cursor() as cursor:
#                     cursor.execute(query, [from_date_parsed, to_date_parsed])
#                     results = cursor.fetchall()

#                     event_start_time = None  # To track when the sensor is triggered

#                     for datetimee, wrong_password_system_locked in results:
#                         status = int(wrong_password_system_locked)

#                         # Check for a transition to "1" (triggered)
#                         if status == 1 and event_start_time is None:
#                             event_start_time = datetimee
#                             transitions.append(("Door Blocked", datetimee, None))

#                         # Check for a transition back to "0" (normal)
#                         elif status == 0 and event_start_time is not None:
#                             duration = datetimee - event_start_time
#                             transitions.append(("Door Unblocked", datetimee, duration))
#                             event_start_time = None

#             except Exception as e:
#                 error = str(e)

#     return render(request, 'door_blocked_logs.html', {
#         'DeviceID': DeviceID,
#         'transitions': transitions,
#         'from_date': from_date,
#         'to_date': to_date,
#         'error': error,
#     })


@login_required(login_url='login')
def door_blocking_logs(request, DeviceID):

    results = []  # Empty list to hold final paginated records
    error = None  # Variable to hold error message if any occurs

    to_date = datetime.now().date()  # Get today’s date
    from_date = to_date - timedelta(days=4)  # Default from_date is 15 days before today

    # Convert both dates to string in 'YYYY-MM-DD' format for use in query and HTML input fields
    from_date = from_date.strftime('%Y-%m-%d')
    to_date = to_date.strftime('%Y-%m-%d')

    # Check if user submitted the form via POST
    if request.method == 'POST':
        from_date = request.POST.get('from_date')  # Get value from form input
        to_date = request.POST.get('to_date')      # Get value from form input

        # Check if both dates were entered
        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            try:
                # Dynamically construct the database table name using the DeviceID
                table_name = f'tbl_alarm_{DeviceID}'

                # Write a raw SQL query to get datetime and temperature where available
                query = f"""
                    SELECT datetime, wrong_password_system_locked 
                    FROM {table_name}
                    WHERE wrong_password_system_locked IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY id DESC
                """

                # Open a cursor to run the query
                with connection.cursor() as cursor:
                    # Execute the query with date range as parameters
                    cursor.execute(query, [from_date, to_date])

                    # Fetch all matching rows
                    all_rows = cursor.fetchall()

                    # Create Django paginator object, 50 rows per page
                    paginator = Paginator(all_rows, 50)

                    # Get the current page number from GET parameters, default to page 1
                    page_number = request.GET.get('page', 1)

                    # Fetch the appropriate page using Paginator
                    page_obj = paginator.get_page(page_number)

                    # Assign current page's data to results
                    results = page_obj

            except Exception as e:
                # Handle any error that occurs and show user-friendly message
                error = f"Error occurred: {e}"
    else:
        from_date = request.GET.get('from_date', from_date)
        to_date = request.GET.get('to_date', to_date)
        # If method is GET, we also want to paginate default data (last 15 days)
        try:
            table_name = f'tbl_alarm_{DeviceID}'
            query = f"""
                    SELECT datetime, wrong_password_system_locked 
                    FROM {table_name}
                    WHERE wrong_password_system_locked IS NOT NULL
                    AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """
            with connection.cursor() as cursor:
                cursor.execute(query, [from_date, to_date])
                all_rows = cursor.fetchall()

                paginator = Paginator(all_rows, 50)
                page_number = request.GET.get('page', 1)
                page_obj = paginator.get_page(page_number)
                results = page_obj

        except Exception as e:
            error = f"Error occurred: {e}"


    # Build context dictionary to pass to template
    context = {
        'DeviceID': DeviceID,
        'results': results,  # Only the current page's records
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }
    
    return render(request, 'door_blocked_logs.html', context)

@login_required(login_url='login')
def download_door_block_excel(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel
        query = f"""
                    SELECT datetime,
                           CASE
                               WHEN wrong_password_system_locked = '0' THEN 'Unlocked'
                               WHEN wrong_password_system_locked = '1' THEN 'Locked'  
                               ELSE 'Unknown'                      
                           END AS wrong_password_system_locked
                    FROM {table_name}
                    WHERE wrong_password_system_locked IS NOT NULL
                      AND DATE(datetime) BETWEEN %s AND %s
                    ORDER BY datetime DESC
                """

        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"DOOR_BLOCK_Logs_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)



#=======================================================================================================


@login_required(login_url='login')
def door_master_key_logs(request, DeviceID):
    today = datetime.today().date()

    # Calculate the date one month back
    one_month_back = today - timedelta(days=15)

    # Format the dates as YYYY-MM-DD
    from_date = one_month_back.strftime("%Y-%m-%d")
    to_date = today.strftime("%Y-%m-%d")

    error = None
    transitions = []
    image_files = []

    # Directory containing images
    image_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads', str(DeviceID))

    if request.method == 'POST':
        from_date = request.POST.get('from_date', from_date)
        to_date = request.POST.get('to_date', to_date)

        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            try:
                # Parse dates
                to_date_parsed = make_aware(datetime.strptime(to_date, "%Y-%m-%d")) + timedelta(days=1) - timedelta(microseconds=1)
                from_date_parsed = make_aware(datetime.strptime(from_date, "%Y-%m-%d"))

                # SQL Query to fetch logs
                table_name = f'tbl_alarm_{DeviceID}'
                query = f"""
                    SELECT datetime, master_key_lock_open
                    FROM {table_name}
                    WHERE master_key_lock_open IS NOT NULL 
                    AND datetime BETWEEN %s AND %s
                    ORDER BY datetime
                """

                with connection.cursor() as cursor:
                    cursor.execute(query, [from_date_parsed, to_date_parsed])
                    results = cursor.fetchall()

                    event_start_time = None

                    for datetimee, master_key_lock_open in results:
                        status = int(master_key_lock_open)

                        if status == 1 and event_start_time is None:
                            event_start_time = datetimee
                            transitions.append(("Door Opened from Master Key", datetimee, None))

                        elif status == 0 and event_start_time is not None:
                            duration = datetimee - event_start_time
                            transitions.append(("Door Closed", datetimee, duration))
                            event_start_time = None

                # Filter images in the given date range
                if os.path.exists(image_dir):
                    pattern = re.compile(rf"^{DeviceID}__\d{{8}}-\d{{6}}\.jpg$")
                    for file_name in os.listdir(image_dir):
                        if pattern.match(file_name):
                            # Extract date from filename
                            date_str = file_name.split('__')[1].split('-')[0]
                            file_date = datetime.strptime(date_str, "%Y%m%d").date()
                            if from_date_parsed.date() <= file_date <= to_date_parsed.date():
                                image_files.append(file_name)

            except Exception as e:
                error = str(e)

    return render(request, 'door_master_key_logs.html', {
        'DeviceID': DeviceID,
        'transitions': transitions,
        'from_date': from_date,
        'to_date': to_date,
        'error': error,
        'image_files': image_files,
    })


#=======================================================================================================


@login_required(login_url='login')  # Redirect to login page if not authenticated
def hups_logs(request, DeviceID):
  
    results = []  # Will hold paginated results
    error = None  # For showing any form validation or query error messages

    # Default: 15 days range from today
    default_to_date = datetime.now().date()
    default_from_date = default_to_date - timedelta(days=3)

    # Format to 'YYYY-MM-DD' strings for HTML and SQL
    default_from_date_str = default_from_date.strftime('%Y-%m-%d')
    default_to_date_str = default_to_date.strftime('%Y-%m-%d')

    # Initialize with default values
    from_date = default_from_date_str
    to_date = default_to_date_str

    # If form is submitted (POST method), extract the dates and redirect with GET
    if request.method == 'POST':
        from_date = request.POST.get('from_date')
        to_date = request.POST.get('to_date')

 

        # If either date is missing, return error message
        if not from_date or not to_date:
            error = 'Please provide both From Date and To Date.'
        else:
            # Redirect to same page with GET params (so pagination can work)
            return redirect(f"{request.path}?from_date={from_date}&to_date={to_date}")

    else:
        # If redirected or landed with GET, extract dates from query parameters
        from_date = request.GET.get('from_date', default_from_date_str)
        to_date = request.GET.get('to_date', default_to_date_str)



    # Only proceed if both dates are present and no error so far
    if from_date and to_date and not error:
        try:
            table_name = f'tbl_alarm_{DeviceID}'  # Table for that device


            # query = f"""
            #         SELECT 
            #             datetime,  -- Timestamp of the data record
                        
            #             extracting_inv_serial_num_ascii,  -- Inverter serial number
            #             -- Mapping inverter status codes to readable strings using CASE
            #             CASE extracting_inv_status_decimal
            #                 WHEN 67 THEN 'Inverter'
            #                 WHEN 101 THEN 'Bypass'
            #                 WHEN 59 THEN 'Fail Safe'
            #                 WHEN 53 THEN 'System'
            #                 WHEN 108 THEN 'OFF mode'
            #                 ELSE 'Unknown'
            #             END AS inverter_status,
                
            #             extracting_inv_ac_op_voltage_decimal,  -- Inverter AC output voltage
            #             extracting_current_decimal,            -- Inverter current
            #             extracting_dc_ip_voltage_decimal,      -- Inverter DC input voltage
            #             extracting_temp_decimal,               -- Inverter temperature
            #             extracting_software_ver_hex_ascii,     -- Inverter software version
                        
            #             Batterydata_serial_number_ascii_final,                 -- Battery serial number
            #             Batterydata_battery_current_decimal_final,             -- Battery current
            #             Batterydata_battery_voltage_decimal_final,             -- Battery voltage
            #             Batterydata_Battery_soc_decimal_final,                 -- State of charge
            #             Batterydata_battery_soh_decimal_final,                 -- State of health
            #             Batterydata_cell_min_voltage_decimal_final,            -- Min cell voltage
            #             Batterydata_cell_max_volatge_decimal_final,            -- Max cell voltage
            #             Batterydata_cell_max_temp_decimal_final,               -- Max cell temperature
            #             Batterydata_cycles_count_decimal_final,                -- Battery charge/discharge cycles
            #             Batterydata_Total_battery_capcity_decimal_final,       -- Total capacity
            #             Battery_data_battery_bank_estimated_backup_time_final, -- Estimated backup time
            #             Battery_data_module_remaining_ah_final,                -- Remaining ampere-hour
                        
            #             -- Mapping battery status code to human-readable string
            #             CASE
            #             WHEN `Batterydata_Total_battery_capcity_decimal_final` = '0' THEN 'COMM FAIL'          -- If total capacity is 0 → Comm Fail
            #             ELSE
            #                 CASE
            #                     WHEN `Battery_data_battery_status_final` = '0' THEN 'Idle'                     -- If status is 0 → Idle
            #                     WHEN `Battery_data_battery_status_final` = '1' THEN 'Charge'                   -- If status is 1 → Charging
            #                     WHEN `Battery_data_battery_status_final` = '2' THEN 'Discharge'                -- If status is 2 → Discharging
            #                     WHEN `Battery_data_battery_status_final` = '4' THEN 'Disconnected'             -- If status is 4 → Disconnected
            #                     ELSE 'Unknown'                                                                 -- Any other value → Unknown
            #                 END
            #             END AS battery_status  ,
                
            #             Rectifier1_Serial_num_final,         -- Rectifier 1 serial number
            #             Rectifier1_Ac_input_voltage_final,   -- Rectifier 1 AC input voltage
            #             Rectifier1_Ac_input_Current_final,   -- Rectifier 1 AC input current
            #             Rectifier1_AC_Frequency_final,       -- Rectifier 1 frequency
                
            #             -- Mapping Rectifier 1 status codes to meaningful labels
            #             CASE Rectifier1_Status_final
            #                 WHEN '0' THEN 'Comm Fail'
            #                 WHEN '1' THEN 'Ok'
            #                 WHEN '2' THEN 'Fail'
            #                 WHEN '3' THEN 'Fail-OV'
            #                 WHEN '4' THEN 'Fail-Fan'
            #                 WHEN '5' THEN 'Prot-Disabled'
            #                 WHEN '6' THEN 'Prot-SafeMode'
            #                 WHEN '7' THEN 'Prot-OL'
            #                 WHEN '8' THEN 'Prot-High Temp'
            #                 WHEN '9' THEN 'Prot-AC High'
            #                 WHEN '10' THEN 'Prot-Freq Abn'
            #                 WHEN '11' THEN 'Prot-Grid Abn'
            #                 WHEN '12' THEN 'Ok-InpV Derate'
            #                 WHEN '13' THEN 'Ok-Temp Derate'
            #                 WHEN '14' THEN 'Ok-OutV Derate'
            #                 WHEN '15' THEN 'Ok-Curr Limit'
            #                 WHEN '16' THEN 'Ok-UV'
            #                 ELSE 'Unknown'
            #             END AS rectifier1_status,
                
            #             Rectifier1_DC_Output_Voltage_final,  -- Rectifier 1 DC output voltage
            #             Rectifier1_DC_Output_Current_final,  -- Rectifier 1 DC output current
            #             Rectifier1_Delta_Temperature_final,  -- Rectifier 1 temperature delta
            #             Rectifier1_HWGrpId_Ver_Rev_final,    -- Rectifier 1 hardware version
                
            #             Rectifier2_Serial_num_final,         -- Rectifier 2 serial number
            #             Rectifier2_Ac_input_voltage_final,   -- Rectifier 2 AC input voltage
            #             Rectifier2_Ac_input_Current_final,   -- Rectifier 2 AC input current
            #             Rectifier2_AC_Frequency_final,       -- Rectifier 2 frequency
                
            #             -- Mapping Rectifier 2 status codes
            #             CASE Rectifier2_Status_final
            #                 WHEN '0' THEN 'Comm Fail'
            #                 WHEN '1' THEN 'Ok'
            #                 WHEN '2' THEN 'Fail'
            #                 WHEN '3' THEN 'Fail-OV'
            #                 WHEN '4' THEN 'Fail-Fan'
            #                 WHEN '5' THEN 'Prot-Disabled'
            #                 WHEN '6' THEN 'Prot-SafeMode'
            #                 WHEN '7' THEN 'Prot-OL'
            #                 WHEN '8' THEN 'Prot-High Temp'
            #                 WHEN '9' THEN 'Prot-AC High'
            #                 WHEN '10' THEN 'Prot-Freq Abn'
            #                 WHEN '11' THEN 'Prot-Grid Abn'
            #                 WHEN '12' THEN 'Ok-InpV Derate'
            #                 WHEN '13' THEN 'Ok-Temp Derate'
            #                 WHEN '14' THEN 'Ok-OutV Derate'
            #                 WHEN '15' THEN 'Ok-Curr Limit'
            #                 WHEN '16' THEN 'Ok-UV'
            #                 ELSE 'Unknown'
            #             END AS rectifier2_status,
                
            #             Rectifier2_DC_Output_Voltage_final,  -- Rectifier 2 DC output voltage
            #             Rectifier2_DC_Output_Current_final,  -- Rectifier 2 DC output current
            #             Rectifier2_Delta_Temperature_final,  -- Rectifier 2 temperature delta
            #             Rectifier2_HWGrpId_Ver_Rev_final,    -- Rectifier 2 hardware version
                
            #             solar_serial_num_final,              -- Solar controller serial number
            #             solar_ip_voltage_final,              -- Solar input voltage
            #             solar_ip_current_final,              -- Solar input current
                
            #             -- Mapping solar controller status
            #             CASE solar_status_final
            #                 WHEN '0' THEN 'Comm Fail'
            #                 WHEN '1' THEN 'Ok'
            #                 WHEN '2' THEN 'Fail'
            #                 WHEN '3' THEN 'Fail-OV'
            #                 WHEN '4' THEN 'Fail-Fan'
            #                 WHEN '5' THEN 'Prot-Disabled'
            #                 WHEN '6' THEN 'Prot-SafeMode'
            #                 WHEN '7' THEN 'Prot-OL'
            #                 WHEN '8' THEN 'Prot-High Temp'
            #                 WHEN '9' THEN 'Prot-AC High'
            #                 WHEN '10' THEN 'Prot-Freq Abn'
            #                 WHEN '11' THEN 'Prot-Grid Abn'
            #                 WHEN '12' THEN 'Ok-InpV Derate'
            #                 WHEN '13' THEN 'Ok-Temp Derate'
            #                 WHEN '14' THEN 'Ok-OutV Derate'
            #                 WHEN '15' THEN 'Ok-Curr Limit'
            #                 WHEN '16' THEN 'Ok-UV'
            #                 ELSE 'Unknown'
            #             END AS solar_status,
                
            #             solar_dc_op_voltage_final,          -- Solar DC output voltage
            #             solar_dc_op_current_final,          -- Solar DC output current
            #             solar_delta_temp_final,             -- Solar temperature delta
            #             solar_HWGrpId_Ver_Rev_final         -- Solar hardware version
                
            #         FROM {table_name}  -- Dynamically injected table name
            #         WHERE extracting_inv_serial_num_ascii IS NOT NULL  -- Filter: inverter serial number must be present
            #           AND extracting_inv_serial_num_ascii != ''        -- Filter: non-empty serial number
            #           AND DATE(datetime) BETWEEN %s AND %s             -- Filter: date range condition
            #         ORDER BY datetime DESC                              -- Sort: most recent entries first
            #     """

            # Raw SQL query to fetch log data
            query = f"""
                    SELECT 
                        datetime,  -- Timestamp of the data record
                        
                        -- Always return serial as '' if it's NULL or empty
                        extracting_inv_serial_num_ascii,
                        
                        -- Mapping inverter status codes to readable strings using CASE
                        CASE extracting_inv_status_decimal
                            WHEN 67 THEN 'Inverter'
                            WHEN 101 THEN 'Bypass'
                            WHEN 59 THEN 'Fail Safe'
                            WHEN 53 THEN 'System'
                            WHEN 108 THEN 'OFF mode'
                            ELSE 'Unknown'
                        END AS inverter_status,
                    
                        extracting_inv_ac_op_voltage_decimal,  -- Inverter AC output voltage
                        extracting_current_decimal,            -- Inverter current
                        extracting_dc_ip_voltage_decimal,      -- Inverter DC input voltage
                        extracting_temp_decimal,               -- Inverter temperature
                        COALESCE(NULLIF(extracting_software_ver_hex_ascii, ''), '') AS extracting_software_ver_hex_ascii,     -- Inverter software version
                        
                        -- Always return battery serial as '' if it's NULL or empty
                        COALESCE(NULLIF(Batterydata_serial_number_ascii_final, ''), '') AS Batterydata_serial_number_ascii_final,
                        
                        Batterydata_battery_current_decimal_final,             
                        Batterydata_battery_voltage_decimal_final,             
                        Batterydata_Battery_soc_decimal_final,                 
                        Batterydata_battery_soh_decimal_final,                 
                        Batterydata_cell_min_voltage_decimal_final,            
                        Batterydata_cell_max_volatge_decimal_final,            
                        Batterydata_cell_max_temp_decimal_final,               
                        Batterydata_cycles_count_decimal_final,                
                        Batterydata_Total_battery_capcity_decimal_final,       
                        Battery_data_battery_bank_estimated_backup_time_final, 
                        Battery_data_module_remaining_ah_final,                
                        
                        -- Mapping battery status code to human-readable string
                        CASE
                            WHEN `Batterydata_Total_battery_capcity_decimal_final` = '0' THEN 'COMM FAIL'
                            ELSE
                                CASE
                                    WHEN `Battery_data_battery_status_final` = '0' THEN 'Idle'
                                    WHEN `Battery_data_battery_status_final` = '1' THEN 'Charge'
                                    WHEN `Battery_data_battery_status_final` = '2' THEN 'Discharge'
                                    WHEN `Battery_data_battery_status_final` = '4' THEN 'Disconnected'
                                    ELSE 'Unknown'
                                END
                        END AS battery_status,
                        
                        Rectifier1_Serial_num_final,         
                        Rectifier1_Ac_input_voltage_final,   
                        Rectifier1_Ac_input_Current_final,   
                        Rectifier1_AC_Frequency_final,       
                        
                        CASE Rectifier1_Status_final
                            WHEN '0' THEN 'Comm Fail'
                            WHEN '1' THEN 'Ok'
                            WHEN '2' THEN 'Fail'
                            WHEN '3' THEN 'Fail-OV'
                            WHEN '4' THEN 'Fail-Fan'
                            WHEN '5' THEN 'Prot-Disabled'
                            WHEN '6' THEN 'Prot-SafeMode'
                            WHEN '7' THEN 'Prot-OL'
                            WHEN '8' THEN 'Prot-High Temp'
                            WHEN '9' THEN 'Prot-AC High'
                            WHEN '10' THEN 'Prot-Freq Abn'
                            WHEN '11' THEN 'Prot-Grid Abn'
                            WHEN '12' THEN 'Ok-InpV Derate'
                            WHEN '13' THEN 'Ok-Temp Derate'
                            WHEN '14' THEN 'Ok-OutV Derate'
                            WHEN '15' THEN 'Ok-Curr Limit'
                            WHEN '16' THEN 'Ok-UV'
                            ELSE 'Unknown'
                        END AS rectifier1_status,
                        
                        Rectifier1_DC_Output_Voltage_final,  
                        Rectifier1_DC_Output_Current_final,  
                        Rectifier1_Delta_Temperature_final,  
                        Rectifier1_HWGrpId_Ver_Rev_final,    
                        
                        Rectifier2_Serial_num_final,         
                        Rectifier2_Ac_input_voltage_final,   
                        Rectifier2_Ac_input_Current_final,   
                        Rectifier2_AC_Frequency_final,       
                        
                        CASE Rectifier2_Status_final
                            WHEN '0' THEN 'Comm Fail'
                            WHEN '1' THEN 'Ok'
                            WHEN '2' THEN 'Fail'
                            WHEN '3' THEN 'Fail-OV'
                            WHEN '4' THEN 'Fail-Fan'
                            WHEN '5' THEN 'Prot-Disabled'
                            WHEN '6' THEN 'Prot-SafeMode'
                            WHEN '7' THEN 'Prot-OL'
                            WHEN '8' THEN 'Prot-High Temp'
                            WHEN '9' THEN 'Prot-AC High'
                            WHEN '10' THEN 'Prot-Freq Abn'
                            WHEN '11' THEN 'Prot-Grid Abn'
                            WHEN '12' THEN 'Ok-InpV Derate'
                            WHEN '13' THEN 'Ok-Temp Derate'
                            WHEN '14' THEN 'Ok-OutV Derate'
                            WHEN '15' THEN 'Ok-Curr Limit'
                            WHEN '16' THEN 'Ok-UV'
                            ELSE 'Unknown'
                        END AS rectifier2_status,
                        
                        Rectifier2_DC_Output_Voltage_final,  
                        Rectifier2_DC_Output_Current_final,  
                        Rectifier2_Delta_Temperature_final,  
                        Rectifier2_HWGrpId_Ver_Rev_final,    
                        
                        solar_serial_num_final,              
                        solar_ip_voltage_final,              
                        solar_ip_current_final,              
                        
                        CASE solar_status_final
                            WHEN '0' THEN 'Comm Fail'
                            WHEN '1' THEN 'Ok'
                            WHEN '2' THEN 'Fail'
                            WHEN '3' THEN 'Fail-OV'
                            WHEN '4' THEN 'Fail-Fan'
                            WHEN '5' THEN 'Prot-Disabled'
                            WHEN '6' THEN 'Prot-SafeMode'
                            WHEN '7' THEN 'Prot-OL'
                            WHEN '8' THEN 'Prot-High Temp'
                            WHEN '9' THEN 'Prot-AC High'
                            WHEN '10' THEN 'Prot-Freq Abn'
                            WHEN '11' THEN 'Prot-Grid Abn'
                            WHEN '12' THEN 'Ok-InpV Derate'
                            WHEN '13' THEN 'Ok-Temp Derate'
                            WHEN '14' THEN 'Ok-OutV Derate'
                            WHEN '15' THEN 'Ok-Curr Limit'
                            WHEN '16' THEN 'Ok-UV'
                            ELSE 'Unknown'
                        END AS solar_status,
                        
                        solar_dc_op_voltage_final,          
                        solar_dc_op_current_final,          
                        solar_delta_temp_final,             
                        solar_HWGrpId_Ver_Rev_final         
                        
                    FROM {table_name}  -- Dynamically injected table name
                    
                    -- ✅ Filter: ignore both NULL and empty serials
                    WHERE DATE(datetime) BETWEEN %s AND %s
                    
                    ORDER BY datetime DESC;

                """

            # Run raw SQL safely with parameter substitution
            with connection.cursor() as cursor:
                cursor.execute(query, [from_date, to_date])
                all_rows = cursor.fetchall()

                print('all_rows-',all_rows)

                # Paginate results - 50 rows per page
                paginator = Paginator(all_rows, 50)
                page_number = request.GET.get('page', 1)
                page_obj = paginator.get_page(page_number)
                results = page_obj

        except Exception as e:
            error = f"Error occurred: {e}"

    # Prepare context for template
    context = {
        'DeviceID': DeviceID,
        'results': results,
        'all_data': all_rows if 'all_rows' in locals() else [],  # All data for Excel
        'from_date': from_date,
        'to_date': to_date,
        'error': error
    }

    #print('request.method-',request.method,' | context-',context)

    return render(request, 'hups_logs.html', context)






@login_required(login_url='login')
def download_hups_excel_fast(request, DeviceID):
    # Get date range from request parameters
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    if not from_date or not to_date:
        return HttpResponse("Missing from_date or to_date", status=400)

    try:
        table_name = f'tbl_alarm_{DeviceID}'

        # SQL query to get required data for Excel
        query = f"""
                    SELECT 
                        datetime,  -- Timestamp of the data record
                        extracting_inv_serial_num_ascii,
                        
                        
                        -- Mapping inverter status codes to readable strings using CASE
                        
                        CASE extracting_inv_status_decimal
                            WHEN 67 THEN 'Inverter'
                            WHEN 101 THEN 'Bypass'
                            WHEN 59 THEN 'Fail Safe'
                            WHEN 53 THEN 'System'
                            WHEN 108 THEN 'OFF mode'
                            ELSE 'Unknown'
                        END AS inverter_status,
                    
                        extracting_inv_ac_op_voltage_decimal,  -- Inverter AC output voltage
                        extracting_current_decimal,            -- Inverter current
                        extracting_dc_ip_voltage_decimal,      -- Inverter DC input voltage
                        extracting_temp_decimal,               -- Inverter temperature
                        -- Always return serial as '' if it's NULL or empty
                        COALESCE(NULLIF(extracting_software_ver_hex_ascii, ''), '') AS extracting_software_ver_hex_ascii,     -- Inverter software version
                        
                        -- Always return battery serial as '' if it's NULL or empty
                        COALESCE(NULLIF(Batterydata_serial_number_ascii_final, ''), '') AS Batterydata_serial_number_ascii_final,
                        
                        Batterydata_battery_current_decimal_final,             
                        Batterydata_battery_voltage_decimal_final,             
                        Batterydata_Battery_soc_decimal_final,                 
                        Batterydata_battery_soh_decimal_final,                 
                        Batterydata_cell_min_voltage_decimal_final,            
                        Batterydata_cell_max_volatge_decimal_final,            
                        Batterydata_cell_max_temp_decimal_final,               
                        Batterydata_cycles_count_decimal_final,                
                        Batterydata_Total_battery_capcity_decimal_final,       
                        Battery_data_battery_bank_estimated_backup_time_final, 
                        Battery_data_module_remaining_ah_final,                
                        
                        -- Mapping battery status code to human-readable string
                        CASE
                            WHEN `Batterydata_Total_battery_capcity_decimal_final` = '0' THEN 'COMM FAIL'
                            ELSE
                                CASE
                                    WHEN `Battery_data_battery_status_final` = '0' THEN 'Idle'
                                    WHEN `Battery_data_battery_status_final` = '1' THEN 'Charge'
                                    WHEN `Battery_data_battery_status_final` = '2' THEN 'Discharge'
                                    WHEN `Battery_data_battery_status_final` = '4' THEN 'Disconnected'
                                    ELSE 'Unknown'
                                END
                        END AS battery_status,
                        
                        Rectifier1_Serial_num_final,         
                        Rectifier1_Ac_input_voltage_final,   
                        Rectifier1_Ac_input_Current_final,   
                        Rectifier1_AC_Frequency_final,       
                        
                        CASE Rectifier1_Status_final
                            WHEN '0' THEN 'Comm Fail'
                            WHEN '1' THEN 'Ok'
                            WHEN '2' THEN 'Fail'
                            WHEN '3' THEN 'Fail-OV'
                            WHEN '4' THEN 'Fail-Fan'
                            WHEN '5' THEN 'Prot-Disabled'
                            WHEN '6' THEN 'Prot-SafeMode'
                            WHEN '7' THEN 'Prot-OL'
                            WHEN '8' THEN 'Prot-High Temp'
                            WHEN '9' THEN 'Prot-AC High'
                            WHEN '10' THEN 'Prot-Freq Abn'
                            WHEN '11' THEN 'Prot-Grid Abn'
                            WHEN '12' THEN 'Ok-InpV Derate'
                            WHEN '13' THEN 'Ok-Temp Derate'
                            WHEN '14' THEN 'Ok-OutV Derate'
                            WHEN '15' THEN 'Ok-Curr Limit'
                            WHEN '16' THEN 'Ok-UV'
                            ELSE 'Unknown'
                        END AS rectifier1_status,
                        
                        Rectifier1_DC_Output_Voltage_final,  
                        Rectifier1_DC_Output_Current_final,  
                        Rectifier1_Delta_Temperature_final,  
                        Rectifier1_HWGrpId_Ver_Rev_final,    
                        
                        Rectifier2_Serial_num_final,         
                        Rectifier2_Ac_input_voltage_final,   
                        Rectifier2_Ac_input_Current_final,   
                        Rectifier2_AC_Frequency_final,       
                        
                        CASE Rectifier2_Status_final
                            WHEN '0' THEN 'Comm Fail'
                            WHEN '1' THEN 'Ok'
                            WHEN '2' THEN 'Fail'
                            WHEN '3' THEN 'Fail-OV'
                            WHEN '4' THEN 'Fail-Fan'
                            WHEN '5' THEN 'Prot-Disabled'
                            WHEN '6' THEN 'Prot-SafeMode'
                            WHEN '7' THEN 'Prot-OL'
                            WHEN '8' THEN 'Prot-High Temp'
                            WHEN '9' THEN 'Prot-AC High'
                            WHEN '10' THEN 'Prot-Freq Abn'
                            WHEN '11' THEN 'Prot-Grid Abn'
                            WHEN '12' THEN 'Ok-InpV Derate'
                            WHEN '13' THEN 'Ok-Temp Derate'
                            WHEN '14' THEN 'Ok-OutV Derate'
                            WHEN '15' THEN 'Ok-Curr Limit'
                            WHEN '16' THEN 'Ok-UV'
                            ELSE 'Unknown'
                        END AS rectifier2_status,
                        
                        Rectifier2_DC_Output_Voltage_final,  
                        Rectifier2_DC_Output_Current_final,  
                        Rectifier2_Delta_Temperature_final,  
                        Rectifier2_HWGrpId_Ver_Rev_final,    
                        
                        solar_serial_num_final,              
                        solar_ip_voltage_final,              
                        solar_ip_current_final,              
                        
                        CASE solar_status_final
                            WHEN '0' THEN 'Comm Fail'
                            WHEN '1' THEN 'Ok'
                            WHEN '2' THEN 'Fail'
                            WHEN '3' THEN 'Fail-OV'
                            WHEN '4' THEN 'Fail-Fan'
                            WHEN '5' THEN 'Prot-Disabled'
                            WHEN '6' THEN 'Prot-SafeMode'
                            WHEN '7' THEN 'Prot-OL'
                            WHEN '8' THEN 'Prot-High Temp'
                            WHEN '9' THEN 'Prot-AC High'
                            WHEN '10' THEN 'Prot-Freq Abn'
                            WHEN '11' THEN 'Prot-Grid Abn'
                            WHEN '12' THEN 'Ok-InpV Derate'
                            WHEN '13' THEN 'Ok-Temp Derate'
                            WHEN '14' THEN 'Ok-OutV Derate'
                            WHEN '15' THEN 'Ok-Curr Limit'
                            WHEN '16' THEN 'Ok-UV'
                            ELSE 'Unknown'
                        END AS solar_status,
                        
                        solar_dc_op_voltage_final,          
                        solar_dc_op_current_final,          
                        solar_delta_temp_final,             
                        solar_HWGrpId_Ver_Rev_final         
                        
                    FROM {table_name}  -- Dynamically injected table name
                    
                    -- ✅ Filter: ignore both NULL and empty serials
                    WHERE DATE(datetime) BETWEEN %s AND %s
                    
                    ORDER BY datetime DESC;

                """

        # Fetch data from DB
        with connection.cursor() as cursor:
            cursor.execute(query, [from_date, to_date])
            rows = cursor.fetchall()
            headers = [col[0] for col in cursor.description]

        # Use in-memory buffer for file
        output = BytesIO()

        # Create workbook using xlsxwriter
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet("Logs")

        # Write headers (first row)
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header)

        # Write data rows
        for row_num, row in enumerate(rows, start=1):
            for col_num, cell in enumerate(row):
                # Clean cell value: remove null bytes and protect against formula injection
                if cell is None:
                    safe_val = ""
                else:
                    safe_val = str(cell).replace('\x00', '')
                    if safe_val.startswith("="):
                        safe_val = "'" + safe_val
                worksheet.write(row_num, col_num, safe_val)

        # Close workbook (writes data to buffer)
        workbook.close()
        output.seek(0)

        # Send file as response
        filename = f"HUPS_Logs_{DeviceID}_{from_date}_to_{to_date}.xlsx"
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    except Exception as e:
        return HttpResponse(f"Error generating Excel: {e}", status=500)
        

#=======================================================================================================


@login_required(login_url='login')
def door_user_photo_logs(request, DeviceID):
    images = []

    # Handle both POST and GET for filtering and pagination
    from_date = request.POST.get('from_date') or request.GET.get('from_date')
    to_date = request.POST.get('to_date') or request.GET.get('to_date')

    if from_date and to_date:
        from_date_obj = datetime.strptime(from_date, "%Y-%m-%d").date()
        to_date_obj = datetime.strptime(to_date, "%Y-%m-%d").date()

        image_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads', str(DeviceID))

        if os.path.exists(image_dir):
            for file_name in os.listdir(image_dir):
                if file_name.startswith(f'{DeviceID}_') and file_name.endswith('.jpg'):
                    try:
                        # Extract timestamp from filename
                        date_time_part = file_name.split('_')[-1].replace('.jpg', '')
                        image_datetime = datetime.strptime(date_time_part, "%Y%m%d-%H%M%S")

                        from_datetime = datetime.combine(from_date_obj, datetime.min.time())
                        to_datetime = datetime.combine(to_date_obj, datetime.max.time())

                        if from_datetime <= image_datetime <= to_datetime:
                            images.append({
                                'file_name': file_name,
                                'datetime': image_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                                'timestamp': image_datetime
                            })
                    except Exception:
                        continue

    # Sort images by timestamp (latest first)
    images.sort(key=lambda x: x['timestamp'], reverse=True)

    # Paginate: 20 per page
    paginator = Paginator(images, 20)
    page_number = request.GET.get('page') or 1
    page_obj = paginator.get_page(page_number)

    return render(request, 'door_user_photo_logs.html', {
        'DeviceID': DeviceID,
        'images': page_obj,
        'page_obj': page_obj,
        'from_date': from_date,
        'to_date': to_date,
    })

    

#=======================================================================================================


@login_required(login_url='login')
def door_master_photo_logs(request, DeviceID):
    images = []
    if request.method == 'POST':
        from_date = request.POST.get('from_date')
        to_date = request.POST.get('to_date')

        if from_date and to_date:
            # Convert dates to datetime objects for comparison
            from_date_obj = datetime.strptime(from_date, "%Y-%m-%d").date()
            to_date_obj = datetime.strptime(to_date, "%Y-%m-%d").date()

            # Define the directory containing the images
            image_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads', str(DeviceID))

            if os.path.exists(image_dir):
                # Iterate through all files in the directory
                for file_name in os.listdir(image_dir):
                    if file_name.startswith(f'{DeviceID}__') and file_name.endswith('.jpg'):
                        # Extract date and time part from the filename
                        date_time_part = file_name.split('_')[2].replace('.jpg', '')  # Remove .jpg extension
                        image_date_str, image_time_str = date_time_part.split('-')

                        # Convert image date and time to datetime object
                        image_datetime = datetime.strptime(f"{image_date_str} {image_time_str}", "%Y%m%d %H%M%S")

                        # Convert from_date_obj and to_date_obj to datetime.datetime for comparison
                        from_datetime = datetime.combine(from_date_obj, datetime.min.time())
                        to_datetime = datetime.combine(to_date_obj, datetime.max.time())

                        # Check if image falls within the date range
                        if from_datetime <= image_datetime <= to_datetime:
                            # Append file details to the images list
                            images.append({
                                'file_name': file_name,
                                'datetime': image_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                            })

                

    return render(request, 'door_master_photo_logs.html',{
        'DeviceID': DeviceID,
        'images': images,
    })


#=======================================================================================================


import pandas as pd

@login_required(login_url='login')
def device_signup_view(request):
    if request.method == 'POST':
        form_type = request.POST.get('form_type')

        # ----------- Excel Import Form ----------------
        if form_type == 'excel':
            excel_file = request.FILES.get('excel_file')
            if excel_file:
                try:
                    # Step 1: Read Excel data with string types to preserve leading zeros
                    df = pd.read_excel(excel_file, dtype=str)

                    # Step 2: Validate required columns
                    required_columns = {'user_id', 'username', 'password', 'DeviceID'}
                    if not required_columns.issubset(df.columns):
                        messages.error(request, 'Excel file is missing required columns.')
                        return redirect('device_signup')

                    # Step 3: Check for duplicate (user_id, DeviceID) within the Excel file
                    if df.duplicated(subset=['user_id', 'DeviceID']).any():
                        dup_rows = df[df.duplicated(subset=['user_id', 'DeviceID'])]
                        msg = ', '.join([f"{r['user_id']}:{r['DeviceID']}" for _, r in dup_rows.iterrows()])
                        messages.error(request, f"Duplicate (user_id, DeviceID) pairs in Excel: {msg}")
                        return redirect('device_signup')

                    # Step 4: Check for existing (user_id, DeviceID) in database
                    existing_conflicts = []
                    for _, row in df.iterrows():
                        user_id = row['user_id']
                        DeviceID = row['DeviceID']

                        if LoginDetails.objects.filter(user_id=user_id, DeviceID=DeviceID).exists():
                            existing_conflicts.append(f"{user_id}:{DeviceID}")

                    if existing_conflicts:
                        messages.error(
                            request,
                            f"The following (user_id, DeviceID) pairs already exist in the database: {', '.join(existing_conflicts)}"
                        )
                        return redirect('device_signup')

                    # Step 5: If all good, insert the records
                    for _, row in df.iterrows():
                        LoginDetails.objects.create(
                            user_id=row['user_id'],
                            username=row['username'],
                            password=row['password'],
                            DeviceID=row['DeviceID'],
                            user_photo_dir='',  # No photo from Excel
                        )

                    messages.success(request, 'Excel data imported successfully!')
                    return redirect('login_details_list')

                except Exception as e:
                    messages.error(request, f"Failed to import Excel: {e}")
                    return redirect('device_signup')



        # ----------- Manual Signup Form ----------------
        elif form_type == 'manual':
            # Extract form fields
            userid = request.POST['userid']
            username = request.POST['username']
            password = request.POST['password']
            DeviceID = request.POST['DeviceID']
            photo = request.FILES.get('photo')

            # Validation
            user_id_exists = LoginDetails.objects.filter(user_id=userid, DeviceID=DeviceID).exists()
            password_exists = LoginDetails.objects.filter(password=password, DeviceID=DeviceID).exists()

            if user_id_exists:
                messages.error(request, 'UserID already exists for this Location!!!')
            elif password_exists:
                messages.error(request, 'Password already exists for this Location!!!')
            else:
                # Handle photo upload
                user_photo_path = ''
                if photo:
                    user_photo_dir = os.path.join(settings.BASE_DIR, 'media', 'user_photos')
                    os.makedirs(user_photo_dir, exist_ok=True)
                    user_photo_path = os.path.join(user_photo_dir, f"{userid}_{DeviceID}.jpg")

                    with open(user_photo_path, 'wb+') as destination:
                        for chunk in photo.chunks():
                            destination.write(chunk)

                    user_photo_path = os.path.join('user_photos', f"{userid}_{DeviceID}.jpg")

                # Save entry
                LoginDetails.objects.create(
                    user_id=userid,
                    username=username,
                    password=password,
                    DeviceID=DeviceID,
                    user_photo_dir=user_photo_path,
                )
                messages.success(request, 'Device Signup successful!')
                return redirect('login_details_list')

    return render(request, 'signup.html')




from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import NamedStyle

def download_excel_template(request):
    # Create new workbook and worksheet
    wb = Workbook()
    ws = wb.active
    ws.title = "Device Signup Template"

    # Define headers
    headers = ['user_id', 'username', 'password', 'DeviceID', 'Output File Upload', 'Controller File Upload']

    # Define a named style with text format
    text_style = NamedStyle(name="text_style")
    text_style.number_format = '@'  # '@' means "Text" format in Excel

    # Add the style once
    if "text_style" not in wb.named_styles:
        wb.add_named_style(text_style)

    # Write headers to first row and apply text format
    for col_num, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.style = text_style  # Apply text format to header

        # Apply the style to a few cells below the header (for user's future inputs)
        for row in range(2, 100):  # You can adjust 100 to whatever range you want
            ws.cell(row=row, column=col_num).style = text_style

    # Freeze header row
    ws.freeze_panes = "A2"

    # Create HTTP response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = 'attachment; filename=DeviceSignupTemplate.xlsx'

    # Save workbook to response
    wb.save(response)

    return response


#=======================================================================================================


@login_required(login_url='login')
def user_login_details_list(request):
    login_details = UserLoginDetails.objects.all()  # Fetch all LoginDetails objects
    return render(request, 'user_login_details_list.html', {'login_details': login_details})


#=======================================================================================================


@login_required(login_url='login')
def edit_user_login_detail(request, username):
    # Get the specific login detail by ID
    user_login_detail = get_object_or_404(UserLoginDetails, username=username)
    # Fetch the associated User object
    user = get_object_or_404(User, username=username)
    
    if request.method == 'POST':
        # Extract new values from the form
        new_password = request.POST['password']
        admin_privi = request.POST.get('admin_privilages', 'off')

        

        # If no conflicts, save the updated data
        user_login_detail.password = new_password
        user_login_detail.save()

        
        user.set_password(new_password)  # Use set_password to hash the new password

        # Update the is_staff column based on admin_privi
        if admin_privi == 'on':
            user.is_staff = True
        else:
            user.is_staff = False

        # Save the updated user object
        user.save()

        messages.success(request, 'Login details updated successfully!')
        return redirect('user_login_details_list')  # Redirect to list view after saving

    # Render the edit form with the existing login detail data and is_staff status
    context = {
        'login_detail': user_login_detail,
        'is_staff': user.is_staff,  # Pass is_staff status (1 or 0) to the template
    }
    return render(request, 'edit_user_login_detail.html', context)


#=======================================================================================================


@login_required(login_url='login')
def delete_user_login_detail(request, username):
    user_login_detail = get_object_or_404(UserLoginDetails, username=username)
    user = get_object_or_404(User, username=username)
    user_mapping = UserToDeviceMapping.objects.filter(username=username)
    
    user_mapping.delete()
    user_login_detail.delete()  # Delete the login detail
    user.delete()
        
    return redirect('user_login_details_list')  # Redirect to the list view after deleting


#=========================================================================================================================


@login_required(login_url='login')
def door_accessed_during_poweroff_logs(request, DeviceID):
    logs = []  # Initialize empty logs list
    from_date = to_date = None  # Default values for the form
    
    if request.method == 'POST':
        from_date = request.POST.get('from_date')
        to_date = request.POST.get('to_date')

        if from_date and to_date:
            # Convert string input to datetime format for filtering
            from_date = datetime.strptime(from_date, "%Y-%m-%d")
            to_date = datetime.strptime(to_date, "%Y-%m-%d")
            
            # Filter logs based on DeviceID and date range
            logs = ControllerPowerOffLogs.objects.filter(
                DeviceID=DeviceID,
                poweroff_datetime__date__gte=from_date,
                poweron_datetime__date__lte=to_date
            )

 

    return render(request, 'door_accessed_during_poweroff_logs.html', {
        'DeviceID': DeviceID,
        'logs': logs,
        'from_date': from_date.strftime('%Y-%m-%d') if from_date else '',
        'to_date': to_date.strftime('%Y-%m-%d') if to_date else ''
    })


#=========================================================================================================================


@login_required(login_url='login')
def UPSparamterspage(request, DeviceID):
    return render(request, 'UPSparamterspage.html', {'DeviceID': DeviceID})

#+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

@login_required(login_url='login')
def UPSparamterspage_api(request, DeviceID):
    # Get page number and data type from request
    page = request.GET.get('page', 1)
    data_type = request.GET.get('type', 'inverter')  # 'inverter' or 'battery'
    
    # Construct the table name
    table_name = f'tbl_alarm_{DeviceID}'
    
    try:
        with connection.cursor() as cursor:
            twelve_hours_ago = datetime.now() - timedelta(hours=12)
            
            # Base query
            base_query = f"""
                SELECT 
                    `datetime`,
                    `DeviceID`
            """
            
            # Add fields based on data type
            if data_type == 'inverter':
                base_query += """
                    ,
                    `extracting_inv_serial_num_ascii` as serial_num,
                    
                    -- ✅ Conditional logic to assign meaningful status names
                    CASE
                        WHEN `extracting_inv_status_decimal` = 67 THEN 'Inverter'        -- If value is 67, set status to 'Inverter'
                        WHEN `extracting_inv_status_decimal` = 101 THEN 'Bypass'         -- If value is 101, set status to 'Bypass'
                        WHEN `extracting_inv_status_decimal` = 59 THEN 'Fail Safe'       -- If value is 59, set status to 'Fail Safe'
                        WHEN `extracting_inv_status_decimal` = 53 THEN 'System'          -- If value is 53, set status to 'System'
                        WHEN `extracting_inv_status_decimal` = 108 THEN 'OFF mode'       -- If value is 108, set status to 'OFF mode'
                        ELSE 'Unknown'                                                   -- For all other values, default to 'Unknown'
                    END AS status,
                    
                    `extracting_inv_ac_op_voltage_decimal` as ac_voltage,                -- AC operating voltage
                    `extracting_current_decimal` as current,                             -- Current value
                    `extracting_dc_ip_voltage_decimal` as dc_voltage,                    -- DC input voltage
                    `extracting_temp_decimal` as temperature,                            -- Temperature reading
                    `extracting_software_ver_hex_ascii` as software_version              -- Software version in hex-ascii
                """
            elif data_type == 'battery':
                base_query += """
                    ,
                    `Batterydata_serial_number_ascii_final` as battery_serial_number,                          -- Serial number of the battery
                    `Batterydata_battery_current_decimal_final` as current,                                    -- Current from the battery
                    `Batterydata_battery_voltage_decimal_final` as voltage,                                    -- Voltage of the battery
                    `Batterydata_Battery_soc_decimal_final` as soc,                                            -- State of charge
                    `Batterydata_battery_soh_decimal_final` as soh,                                            -- State of health
                    `Batterydata_cell_min_voltage_decimal_final` as min_cell_voltage,                          -- Minimum cell voltage
                    `Batterydata_cell_max_volatge_decimal_final` as max_cell_voltage,                          -- Maximum cell voltage
                    `Batterydata_cell_max_temp_decimal_final` as max_temp,                                     -- Maximum temperature among cells
                    `Batterydata_cycles_count_decimal_final` as cycles,                                        -- Number of charge/discharge cycles
                    `Batterydata_Total_battery_capcity_decimal_final` as total_capacity,                       -- Total battery capacity
                    `Battery_data_battery_bank_estimated_backup_time_final` as battery_bank_estimated_backup_time, -- Estimated backup time
                    `Battery_data_module_remaining_ah_final` as module_remaining_ah,                           -- Remaining Ampere-Hour in module
                
                    -- ✅ Conditional logic to derive battery_status using nested CASE
                    CASE
                        WHEN `Batterydata_Total_battery_capcity_decimal_final` = '0' THEN 'COMM FAIL'          -- If total capacity is 0 → Comm Fail
                        ELSE
                            CASE
                                WHEN `Battery_data_battery_status_final` = '0' THEN 'Idle'                     -- If status is 0 → Idle
                                WHEN `Battery_data_battery_status_final` = '1' THEN 'Charge'                   -- If status is 1 → Charging
                                WHEN `Battery_data_battery_status_final` = '2' THEN 'Discharge'                -- If status is 2 → Discharging
                                WHEN `Battery_data_battery_status_final` = '4' THEN 'Disconnected'             -- If status is 4 → Disconnected
                                ELSE 'Unknown'                                                                 -- Any other value → Unknown
                            END
                    END AS battery_status                                                                      -- Alias name for resulting column
                """
            elif data_type == 'rectifier1':
                base_query += """,
                    `Rectifier1_Ac_input_voltage_final` as ac_ip_vol,
                    `Rectifier1_Ac_input_Current_final` as ac_ip_curr,
                    `Rectifier1_AC_Frequency_final` as ac_freq,
                    CASE
                        WHEN `Rectifier1_Status_final` = '0' THEN 'Comm Fail'             -- 0 → Communication Fail
                        WHEN `Rectifier1_Status_final` = '1' THEN 'Ok'                    -- 1 → Everything is OK
                        WHEN `Rectifier1_Status_final` = '2' THEN 'Fail'                  -- 2 → General Failure
                        WHEN `Rectifier1_Status_final` = '3' THEN 'Fail-OV'               -- 3 → Over Voltage Failure
                        WHEN `Rectifier1_Status_final` = '4' THEN 'Fail-Fan'              -- 4 → Fan Failure
                        WHEN `Rectifier1_Status_final` = '5' THEN 'Prot-Disabled'         -- 5 → Protection Disabled
                        WHEN `Rectifier1_Status_final` = '6' THEN 'Prot-SafeMode'         -- 6 → Entered Safe Mode
                        WHEN `Rectifier1_Status_final` = '7' THEN 'Prot-OL'               -- 7 → Overload Protection
                        WHEN `Rectifier1_Status_final` = '8' THEN 'Prot-High Temp'        -- 8 → High Temperature Protection
                        WHEN `Rectifier1_Status_final` = '9' THEN 'Prot-AC High'          -- 9 → High AC Voltage Protection
                        WHEN `Rectifier1_Status_final` = '10' THEN 'Prot-Freq Abn'        -- 10 → Frequency Abnormal
                        WHEN `Rectifier1_Status_final` = '11' THEN 'Prot-Grid Abn'        -- 11 → Grid Abnormal
                        WHEN `Rectifier1_Status_final` = '12' THEN 'Ok-InpV Derate'       -- 12 → Input Voltage Derating
                        WHEN `Rectifier1_Status_final` = '13' THEN 'Ok-Temp Derate'       -- 13 → Temperature Derating
                        WHEN `Rectifier1_Status_final` = '14' THEN 'Ok-OutV Derate'       -- 14 → Output Voltage Derating
                        WHEN `Rectifier1_Status_final` = '15' THEN 'Ok-Curr Limit'       -- 15 → Output Current Derating
                        WHEN `Rectifier1_Status_final` = '16' THEN 'Ok-UV'                -- 16 → Undervoltage OK
                        ELSE 'Unknown'                                                    -- Any other value → Unknown status
                    END AS status,     
                    `Rectifier1_DC_Output_Voltage_final` as dc_op_vol,
                    `Rectifier1_DC_Output_Current_final` as dc_op_curr,
                    `Rectifier1_Ambient_Temperature_final` as amb_temp,
                    `Rectifier1_Delta_Temperature_final` as del_temp,
                    `Rectifier1_HWGrpId_Ver_Rev_final` as HWGrpId_Ver_Rev,
                    `Rectifier1_Serial_num_final` as Serial_num
                """
            elif data_type == 'rectifier2':  # rectifier2
                base_query += """,
                    `Rectifier2_Ac_input_voltage_final` as ac_ip_vol,
                    `Rectifier2_Ac_input_Current_final` as ac_ip_curr,
                    `Rectifier2_AC_Frequency_final` as ac_freq,
                    
                    CASE
                        WHEN `Rectifier2_Status_final` = '0' THEN 'Comm Fail'             -- 0 → Communication Fail
                        WHEN `Rectifier2_Status_final` = '1' THEN 'Ok'                    -- 1 → Everything is OK
                        WHEN `Rectifier2_Status_final` = '2' THEN 'Fail'                  -- 2 → General Failure
                        WHEN `Rectifier2_Status_final` = '3' THEN 'Fail-OV'               -- 3 → Over Voltage Failure
                        WHEN `Rectifier2_Status_final` = '4' THEN 'Fail-Fan'              -- 4 → Fan Failure
                        WHEN `Rectifier2_Status_final` = '5' THEN 'Prot-Disabled'         -- 5 → Protection Disabled
                        WHEN `Rectifier2_Status_final` = '6' THEN 'Prot-SafeMode'         -- 6 → Entered Safe Mode
                        WHEN `Rectifier2_Status_final` = '7' THEN 'Prot-OL'               -- 7 → Overload Protection
                        WHEN `Rectifier2_Status_final` = '8' THEN 'Prot-High Temp'        -- 8 → High Temperature Protection
                        WHEN `Rectifier2_Status_final` = '9' THEN 'Prot-AC High'          -- 9 → High AC Voltage Protection
                        WHEN `Rectifier2_Status_final` = '10' THEN 'Prot-Freq Abn'        -- 10 → Frequency Abnormal
                        WHEN `Rectifier2_Status_final` = '11' THEN 'Prot-Grid Abn'        -- 11 → Grid Abnormal
                        WHEN `Rectifier2_Status_final` = '12' THEN 'Ok-InpV Derate'       -- 12 → Input Voltage Derating
                        WHEN `Rectifier2_Status_final` = '13' THEN 'Ok-Temp Derate'       -- 13 → Temperature Derating
                        WHEN `Rectifier2_Status_final` = '14' THEN 'Ok-OutV Derate'       -- 14 → Output Voltage Derating
                        WHEN `Rectifier2_Status_final` = '15' THEN 'Ok-Curr Limit'       -- 15 → Output Current Derating
                        WHEN `Rectifier2_Status_final` = '16' THEN 'Ok-UV'                -- 16 → Undervoltage OK
                        ELSE 'Unknown'                                                    -- Any other value → Unknown status
                    END AS status,     

                    `Rectifier2_DC_Output_Voltage_final` as dc_op_vol,
                    `Rectifier2_DC_Output_Current_final` as dc_op_curr,
                    `Rectifier2_Ambient_Temperature_final` as amb_temp,
                    `Rectifier2_Delta_Temperature_final` as del_temp,
                    `Rectifier2_HWGrpId_Ver_Rev_final` as HWGrpId_Ver_Rev,
                    `Rectifier2_Serial_num_final` as Serial_num
                """
            else:  # solar
                base_query += """,
                    `solar_ip_voltage_final` as solar_ip_voltage,
                    `solar_ip_current_final` as solar_ip_current,
                    CASE
                        WHEN `solar_status_final` = '0' THEN 'Comm Fail'             -- 0 → Communication Fail
                        WHEN `solar_status_final` = '1' THEN 'Ok'                    -- 1 → Everything is OK
                        WHEN `solar_status_final` = '2' THEN 'Fail'                  -- 2 → General Failure
                        WHEN `solar_status_final` = '3' THEN 'Fail-OV'               -- 3 → Over Voltage Failure
                        WHEN `solar_status_final` = '4' THEN 'Fail-Fan'              -- 4 → Fan Failure
                        WHEN `solar_status_final` = '5' THEN 'Prot-Disabled'         -- 5 → Protection Disabled
                        WHEN `solar_status_final` = '6' THEN 'Prot-SafeMode'         -- 6 → Entered Safe Mode
                        WHEN `solar_status_final` = '7' THEN 'Prot-OL'               -- 7 → Overload Protection
                        WHEN `solar_status_final` = '8' THEN 'Prot-High Temp'        -- 8 → High Temperature Protection
                        WHEN `solar_status_final` = '9' THEN 'Prot-AC High'          -- 9 → High AC Voltage Protection
                        WHEN `solar_status_final` = '10' THEN 'Prot-Freq Abn'        -- 10 → Frequency Abnormal
                        WHEN `solar_status_final` = '11' THEN 'Prot-Grid Abn'        -- 11 → Grid Abnormal
                        WHEN `solar_status_final` = '12' THEN 'Ok-InpV Derate'       -- 12 → Input Voltage Derating
                        WHEN `solar_status_final` = '13' THEN 'Ok-Temp Derate'       -- 13 → Temperature Derating
                        WHEN `solar_status_final` = '14' THEN 'Ok-OutV Derate'       -- 14 → Output Voltage Derating
                        WHEN `solar_status_final` = '15' THEN 'Ok-Curr Limit'       -- 15 → Output Current Derating
                        WHEN `solar_status_final` = '16' THEN 'Ok-UV'                -- 16 → Undervoltage OK
                        ELSE 'Unknown'                                                    -- Any other value → Unknown status
                    END AS solar_status,     

                    `solar_dc_op_voltage_final` as solar_dc_op_voltage,
                    `solar_dc_op_current_final` as solar_dc_op_current,
                    `solar_ambient_temp_final` as solar_ambient_temp,
                    `solar_delta_temp_final` as solar_delta_temp,
                    `solar_HWGrpId_Ver_Rev_final` as solar_HWGrpId_Ver_Rev,
                    `solar_serial_num_final` as solar_serial_num
                """
            
            base_query += f"""
                FROM `{table_name}`
                WHERE `datetime` >= %s
                ORDER BY `datetime` DESC
            """
            
            cursor.execute(base_query, [twelve_hours_ago])
            columns = [col[0] for col in cursor.description]
            data = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            # Paginate the data
            paginator = Paginator(data, 5)  # Show 5 items per page
            page_obj = paginator.get_page(page)
            
            # Convert datetime objects to strings
            for item in page_obj.object_list:
                if 'datetime' in item and isinstance(item['datetime'], datetime):
                    item['datetime'] = item['datetime'].strftime('%Y-%m-%d %H:%M:%S')
            
            context = {
                'DeviceID': DeviceID,
                'data': list(page_obj.object_list),
                'page': page_obj.number,
                'has_next': page_obj.has_next(),
                'has_previous': page_obj.has_previous(),
                'data_type': data_type,
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return JsonResponse(context)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
 

#=========================================================================================================================


@login_required(login_url='login')
def device_details(request):
    return render(request, 'device_details.html')

#+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+

@login_required(login_url='login')
def device_details_api(request):
    now = timezone.now()
    latest_entries = LiveData.objects.all()
    
    active_devices = []
    inactive_devices = []
    faulty_devices = []

    for device in latest_entries:
        device_data = {
            'DeviceID': device.DeviceID,
            'received_datetime': device.received_datetime.strftime('%Y-%m-%d %H:%M:%S') if device.received_datetime else None,
            'leakage_sensor': device.leakage_sensor,
            'smoke_sensor': device.smoke_sensor,
            'Water_Leak_voltage_status': device.Water_Leak_voltage_status,
            'rack_temperature_sensor': device.rack_temperature_sensor,
        }

        faults = []
        if device.received_datetime and (now - device.received_datetime) < timedelta(minutes=3):
            active_devices.append(device_data)
            if device.leakage_sensor == '1':
                faults.append("Flood Sensor")
            if device.smoke_sensor == '1':
                faults.append("Smoke Sensor")
            if device.Water_Leak_voltage_status == '1':
                faults.append("Water Leakage Sensor")
            try:
                if float(device.rack_temperature_sensor) < 0 or float(device.rack_temperature_sensor) > 99:
                    faults.append("Rack Temperature Sensor Issue")
            except:
                pass
            try:
                if float(device.rack_temperature_sensor) > 60:
                    faults.append("High Temperature Detected")
            except:
                pass
        else:
            inactive_devices.append(device_data)

        if faults:
            faulty_devices.append({
                'DeviceID': device.DeviceID,
                'received_datetime': device.received_datetime.strftime('%Y-%m-%d %H:%M:%S') if device.received_datetime else None,
                'faults': faults
            })
    

    return JsonResponse({
        'active_devices': active_devices,
        'inactive_devices': inactive_devices,
        'faulty_devices': faulty_devices,
        'last_updated': now.strftime('%Y-%m-%d %H:%M:%S')
    })  # Send the data back to the frontend


#=========================================================================================================================

# @login_required(login_url='login')  # Ensures that only logged-in users can access this view
# def download_images_view(request, DeviceID):
#     """
#     View to handle downloading images as a ZIP file filtered by date range.
#     """

#     if request.method == 'POST':
#         # Get 'from_date' from the form (e.g. "2024-05-01")
#         from_date_str = request.POST.get('from_date')
#         # Get 'to_date' from the form (e.g. "2024-05-24")
#         to_date_str = request.POST.get('to_date')

#         # Convert the date strings into Python date objects
#         from_date = datetime.strptime(from_date_str, '%Y-%m-%d').date()
#         to_date = datetime.strptime(to_date_str, '%Y-%m-%d').date()

#         # Build the absolute path to the folder: media/uploads/<DeviceID>
#         img_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads', str(DeviceID))

#         # List to store image file paths that match the date range
#         matching_files = []

#         # Loop through all files inside the image directory
#         for filename in os.listdir(img_dir):
#             # Ensure the file ends with .jpg, .jpeg, or .png (case-insensitive)
#             if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
#                 try:
#                     # Example filename: "anyname_20240524-143025.jpg"
#                     # Step 1: Split at underscore (_) and take the last part (e.g., "20240524-143025.jpg")
#                     datetime_part = filename.split('_')[-1].split('.')[0]  # Removes .jpg => "20240524-143025"

#                     # Step 2: Extract only the date part (first 8 characters) => "20240524"
#                     file_date_str = datetime_part.split('-')[0]  # "20240524"

#                     # Step 3: Convert to Python date object
#                     file_date = datetime.strptime(file_date_str, '%Y%m%d').date()

#                     # Step 4: Check if the file date is within the given range
#                     if from_date <= file_date <= to_date:
#                         # Add full file path to matching_files list
#                         matching_files.append(os.path.join(img_dir, filename))

#                 except Exception as e:
#                     # Skip files with invalid formats
#                     pass

#         # Create a downloadable HTTP response with ZIP content type
#         zip_filename = f"{DeviceID}_images_{from_date_str}_to_{to_date_str}.zip"
#         response = HttpResponse(content_type='application/zip')

#         # Set the Content-Disposition header so browser prompts download with the zip file name
#         response['Content-Disposition'] = f'attachment; filename="{zip_filename}"'

#         # Create a ZIP file in memory and write selected images into it
#         with zipfile.ZipFile(response, 'w') as zip_file:
#             for file_path in matching_files:
#                 # Write file to ZIP; arcname strips full path and just adds filename inside ZIP
#                 zip_file.write(file_path, arcname=os.path.basename(file_path))

#         # Return the final ZIP as HTTP response
#         return response

#     # For GET requests, render the date selection form
#     return render(request, 'download_images.html',{'DeviceID':DeviceID})

@login_required(login_url='login')  # Ensures only logged-in users can access
def download_images_view(request, DeviceID):
    """
    View to stream a ZIP of images within a selected date range for a given DeviceID.
    Uses StreamingHttpResponse for efficient memory usage.
    """
    if request.method == 'POST':
        # Get date range from the form
        from_date_str = request.POST.get('from_date')  # Format: 'YYYY-MM-DD'
        to_date_str = request.POST.get('to_date')      # Format: 'YYYY-MM-DD'

        # Convert string inputs into Python date objects
        from_date = datetime.strptime(from_date_str, '%Y-%m-%d').date()
        to_date = datetime.strptime(to_date_str, '%Y-%m-%d').date()

        # Build absolute directory path for the device's image folder
        img_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads', str(DeviceID))

        # List to hold full file paths of images within the specified date range
        matching_files = []

        # Loop over all files in the directory
        for filename in os.listdir(img_dir):
            # Filter only valid image file extensions (case-insensitive)
            if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                try:
                    # Step 1: Split the filename by '_' and take the last part (e.g., "20240524-143025.jpg")
                    datetime_part = filename.split('_')[-1].split('.')[0]  # "20240524-143025"

                    # Step 2: Extract only the date portion ("20240524")
                    file_date_str = datetime_part.split('-')[0]  # "20240524"

                    # Step 3: Convert to Python date object
                    file_date = datetime.strptime(file_date_str, '%Y%m%d').date()

                    # Step 4: If date falls within range, add file to matching list
                    if from_date <= file_date <= to_date:
                        matching_files.append(os.path.join(img_dir, filename))

                except Exception:
                    # Skip any file with an unexpected name format
                    continue

        # Create a streaming ZIP file using zipstream
        zip_stream = ZipFile(mode='w', compression=zipfile.ZIP_DEFLATED)

        # Add files to the ZIP stream with only filenames (no full path)
        for file_path in matching_files:
            zip_stream.write(file_path, arcname=os.path.basename(file_path))

        # Create HTTP response as a streaming ZIP
        zip_filename = f"{DeviceID}_images_{from_date_str}_to_{to_date_str}.zip"
        response = StreamingHttpResponse(
            zip_stream,  # Provide the zip generator
            content_type='application/zip'  # Set content type to ZIP
        )
        # Set Content-Disposition to trigger file download in browser
        response['Content-Disposition'] = f'attachment; filename="{zip_filename}"'

        return response

    # If request method is GET, render the form
    return render(request, 'download_images.html', {'DeviceID': DeviceID})


#=========================================================================================================


@csrf_exempt
def fw_upload_testing(request):
    try:
        if request.method == 'POST':
            json_data = json.loads(request.body)

            DeviceID = json_data.get('LiveData', {}).get('deviceid', '')
            fw_upgrade_controller = json_data.get('LiveData', {}).get('fw_upgrade_controller', False)
            fw_upgrade_hups = json_data.get('LiveData', {}).get('fw_upgrade_hups', False)
            fw_upgrade_processor = json_data.get('LiveData', {}).get('fw_upgrade_processor', False)


            logging.error(f'testing json posting-{json_data}')
            #Firmware upgrade response
            FirmwareUpgrade_ins,FirmwareUpgrade_created = FirmwareUpgrade.objects.get_or_create(DeviceID = DeviceID)

            fw_upgrade_processor_response = '0'
            fw_upgrade_controller_response = '0'
            fw_upgrade_hups_response = '0'
            

            if fw_upgrade_processor:
                a = FirmwareUpgradeLogs.objects.filter(DeviceID=DeviceID, file_type='Processor').last()
                a.completion_time = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
                a.save(update_fields=['completion_time'])
                FirmwareUpgrade_ins.fw_processor_bit = False
                    
            if fw_upgrade_controller:
                b = FirmwareUpgradeLogs.objects.filter(DeviceID=DeviceID, file_type='Controller').last()
                b.completion_time = timezone.now().strftime("%Y-%m-%d %H:%M:%S")
                b.save(update_fields=['completion_time'])
                FirmwareUpgrade_ins.fw_controller_bit = False

            if fw_upgrade_hups:
                FirmwareUpgrade_ins.fw_hups_bit = False

            FirmwareUpgrade_ins.save()


            if FirmwareUpgrade_ins.fw_processor_bit:
                fw_upgrade_processor_response = "1"
            if FirmwareUpgrade_ins.fw_controller_bit:
                fw_upgrade_controller_response = "1"
            if FirmwareUpgrade_ins.fw_hups_bit:
                fw_upgrade_hups_response = "1"

            new_users = []
            updated_users = []
            removed_users = []
            relay_status_for_response = ''
            door_lock_reset_status_for_response = ''
            poweroff_users = []
            Fan_temp_setting = []
            Door_unlock_response = []


            # Step 7: Prepare response JSON with new, updated, and removed users
            if new_users or updated_users or removed_users or relay_status_for_response or door_lock_reset_status_for_response or poweroff_users or Fan_temp_setting or Door_unlock_response or int(fw_upgrade_processor_response) or int(fw_upgrade_controller_response) or int(fw_upgrade_hups_response):
                response_data = {
                    "new_users": new_users,
                    "updated_users": updated_users,
                    "removed_users": removed_users,
                    "relay_status" :[] if relay_status_for_response == '' else {"relay_1and2": relay_status_for_response,},
                    "door_lock":[] if door_lock_reset_status_for_response == '' else {"door_lock_reset_status": door_lock_reset_status_for_response,},
                    "poweroff_users" :[] if not poweroff_users else {"poweroff_users_recieved" : "1",},
                    "Fan_temp_setting" :[] if not Fan_temp_setting else Fan_temp_setting,
                    "Door_unlock_from_ui" :[] if not Door_unlock_response else {"Door_unlock_from_ui_changes" : Door_unlock_response},
                    "fw_upgrade_controller" : [] if (fw_upgrade_controller_response+fw_upgrade_processor_response)=='00' else {"fw_upgrade_controller_response":(fw_upgrade_controller_response+fw_upgrade_processor_response)},
                    "fw_upgrade_hups" : [] if fw_upgrade_hups_response == '0' else {"fw_upgrade_hups_response":fw_upgrade_hups_response},
                }
            else:
                # If no changes, send "no_change"
                response_data = {"no_change": "OK"}


            
            # Return the response
            return JsonResponse(response_data, status=200)

    except Exception as e:
        msg = {'error': str(e)}
        logging.exception('json')
        return JsonResponse(msg, status=400)


#=========================================================================================================


@login_required(login_url='login')
def firmware_upgrade_list(request):
    FirmwareUpgrade_ins = FirmwareUpgrade.objects.get(pk=1)
    pro_last_updated = FirmwareUpgrade_ins.fw_upgrade_processor
    cont_last_updated = FirmwareUpgrade_ins.fw_upgrade_controller
    hups_last_updated = FirmwareUpgrade_ins.fw_upgrade_hups
    context={
        'pro_last_updated' : pro_last_updated,
        'cont_last_updated' : cont_last_updated,
        'hups_last_updated' : hups_last_updated,
    }
    return render(request,'firmware_upgrade_list.html',context)


#=========================================================================================================


@login_required(login_url='login')
def firware_download(request):
    return render(request,'firmware_download.html')


#=========================================================================================================

