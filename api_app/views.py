#REST FRAMEWORK FOR GET REQUEST FOR HFCL

# Import required modules and classes
from rest_framework.decorators import api_view, renderer_classes  
from rest_framework.response import Response                      
from rest_framework import status                             
from rack_controller_app1.models import LiveData,SiteSettings,AcknowledgedAlarm,ActiveAlarm
from rack_controller_app1.models import DeviceMaintainenceLive,DeviceMaintainenceRecords
from .serializers import LiveDataSerializer                       
from django.utils import timezone                         
from datetime import timedelta
from rack_controller_app1.utils import hex_to_binary_for_alarms,hex_to_int_for_alarms,is_device_under_maintenance
from datetime import datetime

import time  # Used to measure time taken by the view
import logging
from django.db import connection

from rest_framework.views import APIView
from collections import defaultdict 
import re
import uuid

from concurrent.futures import ThreadPoolExecutor
import pytz


#=======================================================================================================


@api_view(['GET'])  
def get_live_data(request):
    """
    This view returns all LiveData records as a JSON response.
    Execution time is logged using time.time().
    """

    # start_time = time.time()  # ✅ Start the timer before DB operations

    try:
        # ✅ Step 1: Fetch all LiveData records, ordered by descending ID (latest first)
        data = LiveData.objects.all().order_by('-id')

        # ✅ Step 2 (Optional): If only latest entry is needed, you can use:
        # data = LiveData.objects.latest('id')    # Fetch latest record only
        # serializer = LiveDataSerializer(data)   # Serialize single object (no 'many=True')

        # ✅ Step 3: Serialize all records using the appropriate serializer
        serializer = LiveDataSerializer(data, many=True)

        # ✅ Step 4: Measure how much time the above processing took
        # end_time = time.time()
        # execution_time = end_time - start_time  # Time taken in seconds

        # ✅ Step 5: Log the execution time in terminal/logs for performance tracking
        # logging.error(f"[get_live_data] Execution time: {execution_time:.3f} seconds")

        # ✅ Step 6: Return serialized data as JSON response with status 200 (OK)
        return Response(serializer.data, status=status.HTTP_200_OK)

    except Exception as e:
        # ✅ Step 7: If any exception occurs, return error message with status 500
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


#=======================================================================================================


@api_view(['GET'])
def get_live_data_DeviceID(request, DeviceID):
    """
    This view returns the latest LiveData record for a given DeviceID.
    """
    try:
        # Filter records where DeviceID matches the given parameter
        data = LiveData.objects.filter(DeviceID=DeviceID).order_by('-id')  # Newest records first

        # Check if any data was found
        if not data.exists():
            # If no matching records are found, return 404
            return Response({'message': 'No data found for this DeviceID'}, status=status.HTTP_404_NOT_FOUND)

        # Get the latest record (first in the ordered queryset)
        latest_data = data.first()

        # Serialize the single LiveData instance
        serializer = LiveDataSerializer(latest_data)             # No 'many=True' because it's a single object

        # Return the serialized data as JSON
        return Response(serializer.data, status=status.HTTP_200_OK)

    except Exception as e:
        # In case of any server error, return error message and status 500
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
  

#=======================================================================================================


@api_view(['GET']) 
def get_all_device_info(request):
    """
    Optimized version:
    - Avoids N+1 query by prefetching all LiveData in one query
    - Returns all site/device info with connectivity status
    - Logs total backend execution time
    """

    start_time = time.time()  # ✅ Start timer

    try:
        # ✅ 1. Calculate threshold time for marking devices as "Connected"
        threshold_time = timezone.now() - timedelta(minutes=5)

        # ✅ 2. Fetch all device records from SiteSettings (single DB query)
        site_entries = SiteSettings.objects.values(
            'DeviceID', 'SiteName', 'Latitude', 'Longitude',
            'host_name', 'Ip_addr', 'Subnet', 'Default_gateway'
        )

        # ✅ 3. Convert queryset to list to allow modification
        device_list = list(site_entries)

        # ✅ 4. Extract all DeviceIDs from SiteSettings
        device_ids = [device['DeviceID'] for device in device_list]

        # ✅ 5. Fetch all LiveData entries in one go (avoiding per-device query)
        live_data_entries = LiveData.objects.filter(DeviceID__in=device_ids).values('DeviceID', 'received_datetime')

        # ✅ 6. Build a dictionary to quickly lookup LiveData by DeviceID
        live_data_map = {entry['DeviceID']: entry['received_datetime'] for entry in live_data_entries}

        # ✅ 7. Loop through devices and assign status from cached LiveData map
        for device in device_list:
            device_id = device['DeviceID']  # Get DeviceID

            received_datetime = live_data_map.get(device_id)  # Get received time from pre-fetched data

            if received_datetime:
                # Check if device is connected within threshold
                if received_datetime >= threshold_time:
                    device['Status'] = 'Connected'
                    device['Host_down_timestamp'] = 'Active'
                else:
                    device['Status'] = 'Disconnected'
                    device['Host_down_timestamp'] = received_datetime.strftime("%Y-%m-%dT%H:%M:%S")
            else:
                # No LiveData means disconnected
                device['Status'] = 'Disconnected'
                device['Host_down_timestamp'] = 'No Data'

            # Add extra fields (State and Circle)
            device['State'] = f'State{device_id}'
            device['Circle'] = f'Circle{device_id}'

            try:
                with connection.cursor() as cursor:

                    query = f'''
                        SELECT datetime FROM tbl_alarm_{device_id}
                        LIMIT 1;
                    '''
                    cursor.execute(query)
                    # Fetch the result (first row from the query)
                    result = cursor.fetchone()  # Returns a tuple like: ('2025-06-19 12:34:56',)

                    # Assign the datetime value to the device dictionary
                    device['created_at'] = (result[0]).strftime("%Y-%m-%dT%H:%M:%S") if result else None
            except:
                device['created_at'] = None


        # ✅ 8. Measure backend execution time
        end_time = time.time()
        execution_time = end_time - start_time

        # logging.error(f"[get_all_device_info] Execution time: {execution_time:.3f} seconds")  # ✅ Log time

        # ✅ 9. Return the final response
        return Response({'devices': device_list}, status=status.HTTP_200_OK)

    except Exception as e:
        # Handle and log any error
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


#=======================================================================================================


@api_view(['GET'])
def get_live_alarms(request):
    start_time = time.time()  # Start backend execution timer

    try:
        # ✅ Fetch only required fields for optimization
        live_data_entries = LiveData.objects.only(
            'DeviceID', 'Alaram_status', 'rack_temperature_sensor',
            'ambient_temperature_sensor', 'ath_humidity_sensor',
            'fan_feedback', 'fan_relay_status', 'smoke_sensor',
            'leakage_sensor', 'Water_Leak_voltage_status'
        )

        alarm_reports = []

        # ✅ Define all alarm bitmask maps outside loop
        sys_alarm1_map = {
            0x0001: "Mains Fail", 0x0002: "Site On Battery", 0x0004: "Site Battery Low",
            0x0008: "Battery LVD", 0x0010: "Single Rectifier Fail", 0x0020: "Multiple Rectifier Fail",
            0x0040: "System Over Load", 0x0080: "Mains on Battery Discharge", 0x0100: "Battery Cabinet High temperature",
            0x0200: "Battery Cabinet High temperature Sensor Fail", 0x0400: "DC Voltage High",
            0x0800: "Battery Fuse Fail", 0x1000: "Load Fuse/Load MCB fail/trip", 0x2000: "SPD Fail",
            0x4000: "Cabinet Fire/Smoke"
        }

        sys_alarm2_map = {
            0x0001: "Cabinet High temperature", 0x0002: "Cabinet Fan Fail", 0x0004: "Cabinet Door Open",
            0x0008: "Single Solar MPPT Fail", 0x0010: "Multiple Solar MPPT Fail",
            0x0020: "AC Under Voltage", 0x0040: "AC Over Voltage"
        }

        rect_map = {
            0x0001: "AC Abnormal", 0x0002: "UnderVoltage", 0x0004: "OverVoltage", 0x0008: "Current Limit",
            0x0010: "FanFail", 0x0020: "PFC Fail", 0x0040: "DCOK", 0x0080: "Rectifier Fail",
            0x0100: "Rectifier Disable"
        }

        solar_map = {
            0x0001: "Input Abnormal", 0x0002: "Under Voltage", 0x0004: "Over Voltage", 0x0008: "Current Limit",
            0x0010: "Fan Fail", 0x0020: "PFC Fail", 0x0040: "DCOK", 0x0080: "Fail", 0x0100: "Disable"
        }

        liion_warning_map = {
            0x0001: "Batt. Over Voltage Warning", 0x0002: "Cell Over Voltage Warning",
            0x0004: "Low Voltage Warning", 0x0008: "Low Cell Voltage Warning", 0x0010: "Charge Over Current Warning",
            0x0020: "Discharge Over Current Warning", 0x0080: "MOSFET over Temp. Warning",
            0x0100: "Charge Over temperature Warning", 0x0200: "Discharge over temperature Warning",
            0x0400: "Charge low temperature Warning", 0x0800: "Discharge low temperature Warning",
            0x1000: "Low Capacity Warning", 0x2000: "Low SOH Warning", 0x4000: "Module Isolated ALarm"
        }

        liion_protection_map = {
            0x0001: "Over Voltage protection", 0x0002: "Over Cell Voltage protection",
            0x0004: "Low Voltage protection", 0x0008: "Cell Low Voltage protection",
            0x0010: "Charge over current protection", 0x0020: "Discharge over current protection",
            0x0080: "MOSFET over temp protection", 0x0100: "Charge over Temp. protection",
            0x0200: "Discharge over temperature protection", 0x0400: "Charge Low Temperature protection",
            0x0800: "Discharge Low Temperature protection", 0x1000: "Low Capacity protection",
            0x2000: "Short Circuit protection"
        }

        inverter_alarm_reg1_map = {
            0x0001: "DC Link under voltage protection", 0x0002: "DC Link over voltage protection",
            0x0004: "Battery over current", 0x0008: "Output short", 0x0010: "Output Overload",
            0x0020: "Fault shutdown", 0x0040: "Inverter Over temperature", 0x0080: "Ambient Over temperature",
            0x0100: "pushpull Over temperature", 0x0200: "Output State fault", 0x0400: "Unit state fault",
            0x0800: "AC output not ok", 0x1000: "Fan Fault", 0x2000: "DC input High", 0x4000: "DC input Low",
            0x8000: "AC input Voltage High"
        }

        inverter_alarm_reg2_map = {
            0x0001: "AC Input Voltage Low", 0x0002: "AC input frequency High", 0x0004: "AC input frequency Low",
            0x0008: "DC Abnormal", 0x0010: "AC Abnormal", 0x0020: "Common fault", 0x1000: "Fan Fault"
        }

        for entry in live_data_entries:
            try:
                alarm_str = entry.Alaram_status or '0000000000000000000000000000000000000000'
                sys1, sys2, rec1, rec2 = alarm_str[6:10], alarm_str[10:14], alarm_str[14:18], alarm_str[18:22]
                solar, li_warn, li_prot = alarm_str[22:26], alarm_str[26:30], alarm_str[30:34]
                inv1, inv2 = alarm_str[34:38], alarm_str[38:42]

                def parse_alarm(alarm_hex, alarm_map):
                    try:
                        value = hex_to_int_for_alarms(alarm_hex)
                        return {k: int(value & b != 0) for b, k in alarm_map.items()}
                    except:
                        return {k: 0 for k in alarm_map.values()}

                fan_alarms = {f"Fan{i+1}_running": 0 for i in range(6)}
                fan_alarms.update({f"Fan{i+1}_fault": 0 for i in range(6)})
                try:
                    feedback = list(entry.fan_feedback)
                    relay = list(entry.fan_relay_status[:3])
                    map_idx = [0, 0, 0, 1, 1, 2]
                    for i in range(6):
                        fan_alarms[f"Fan{i+1}_running"] = 1 if feedback[i] == '1' else 0
                        fan_alarms[f"Fan{i+1}_fault"] = 1 if feedback[i] != relay[map_idx[i]] else 0
                except:
                    pass

                # Basic alarms
                alarm_status = {
                    "Smoke or Fire Detected": int(entry.smoke_sensor == '1'),
                    "Flood Detected": int(entry.leakage_sensor == '1'),
                    "Water Leakage": int(entry.Water_Leak_voltage_status == '1'),
                    "Temperature Fail": 0,
                    "High Temperature": 0,
                }
                try:
                    temp = float(entry.rack_temperature_sensor)
                    if temp < 0 or temp > 99:
                        alarm_status["Temperature Fail"] = 1
                    if temp > 60:
                        alarm_status["High Temperature"] = 1
                except:
                    pass

                alarm_reports.append({
                    'DeviceID': entry.DeviceID,
                    'Alarm_Status': alarm_status,
                    'Temperature_values': {
                        "Rack_Temperature": entry.rack_temperature_sensor,
                        "Ambient_Temperature": entry.ambient_temperature_sensor,
                        "Humidity": entry.ath_humidity_sensor,
                    },
                    'Fan_Alarms': fan_alarms,
                    'System_Alarm_Reg1': parse_alarm(sys1, sys_alarm1_map),
                    'System_Alarm_Reg2': parse_alarm(sys2, sys_alarm2_map),
                    'Rectifier1_Alarm': parse_alarm(rec1, rect_map),
                    'Rectifier2_Alarm': parse_alarm(rec2, rect_map),
                    'Solar_Alarm': parse_alarm(solar, solar_map),
                    'LiIon_Warning_Alarm': parse_alarm(li_warn, liion_warning_map),
                    'LiIon_Protection_Alarm': parse_alarm(li_prot, liion_protection_map),
                    'Inverter_Alarm_Reg1': parse_alarm(inv1, inverter_alarm_reg1_map),
                    'Inverter_Alarm_Reg2': parse_alarm(inv2, inverter_alarm_reg2_map),
                })

            except Exception as e:
                logging.warning(f"Error processing device {entry.DeviceID}: {str(e)}")

        # ✅ Measure total time taken
        end_time = time.time()
        execution_time = end_time - start_time
        # logging.error(f"[all-device-live-alarms] Execution time: {execution_time:.3f} seconds")

        return Response({'Live_Alarms': alarm_reports}, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


#=======================================================================================================


@api_view(['GET'])
def get_live_alarms_DeviceID(request,DeviceID):

    try:
            try:
                # Get all LiveData entries
                live_data_entries = LiveData.objects.get(DeviceID=DeviceID)
                alarm_reports = []
            except:
                return Response({'Error': f'DeviceID {DeviceID} not found'}, status=status.HTTP_404_NOT_FOUND)
        

        
            try:
                print('DeviceID', live_data_entries.DeviceID)
                print('Alaram_status_ful_string', live_data_entries.Alaram_status)

                # Initialize all alarm dictionaries with default values (0)
                alarm_data = {
                    # Basic alarms
                    'alarm_status': {
                        "Smoke or Fire Detected": 0,
                        "Flood Detected": 0,
                        "Water Leakage": 0,
                        "Temperature Fail": 0,
                        "High Temperature": 0,
                    },
                    
                    # System alarms
                    'system_alarm_reg1': {
                        "Mains Fail": 0,
                        "Site On Battery": 0,
                        "Site Battery Low": 0,
                        "Battery LVD": 0,
                        "Single Rectifier Fail": 0,
                        "Multiple Rectifier Fail": 0,
                        "System Over Load": 0,
                        "Mains on Battery Discharge": 0,
                        "Battery Cabinet High temperature": 0,
                        "Battery Cabinet High temperature Sensor Fail": 0,
                        "DC Voltage High": 0,
                        "Battery Fuse Fail": 0,
                        "Load Fuse/Load MCB fail/trip": 0,
                        "SPD Fail": 0,
                        "Cabinet Fire/Smoke": 0,
                    },
                    
                    'system_alarm_reg2': {
                        "Cabinet High temperature": 0,
                        "Cabinet Fan Fail": 0,
                        "Cabinet Door Open": 0,
                        "Single Solar MPPT Fail": 0,
                        "Multiple Solar MPPT Fail": 0,
                        "AC Under Voltage": 0,
                        "AC Over Voltage": 0,
                    },
                    
                    # Rectifier alarms
                    'rectifier1_alarm': {
                        "AC Abnormal": 0,
                        "UnderVoltage": 0,
                        "OverVoltage": 0,
                        "Current Limit": 0,
                        "FanFail": 0,
                        "PFC Fail": 0,
                        "DCOK": 0,
                        "Rectifier Fail": 0,
                        "Rectifier Disable": 0,
                    },
                    
                    'rectifier2_alarm': {
                        "AC Abnormal": 0,
                        "UnderVoltage": 0,
                        "OverVoltage": 0,
                        "Current Limit": 0,
                        "FanFail": 0,
                        "PFC Fail": 0,
                        "DCOK": 0,
                        "Rectifier Fail": 0,
                        "Rectifier Disable": 0,
                    },
                    
                    # Solar alarms
                    'solar_alarm': {
                        "Input Abnormal": 0,
                        "Under Voltage": 0,
                        "Over Voltage": 0,
                        "Current Limit": 0,
                        "Fan Fail": 0,
                        "PFC Fail": 0,
                        "DCOK": 0,
                        "Fail": 0,
                        "Disable": 0,
                    },
                    
                    # LiIon alarms
                    'LiIon_Warning_alarm': {
                        "Batt. Over Voltage Warning": 0,
                        "Cell Over Voltage Warning": 0,
                        "Low Voltage Warning": 0,
                        "Low Cell Voltage Warning": 0,
                        "Charge Over Current Warning": 0,
                        "Discharge Over Current Warning": 0,
                        "MOSFET over Temp. Warning": 0,
                        "Charge Over temperature Warning": 0,
                        "Discharge over temperature Warning": 0,
                        "Charge low temperature Warning": 0,
                        "Discharge low temperature Warning": 0,
                        "Low Capacity Warning": 0,
                        "Low SOH Warning": 0,
                        "Module Isolated ALarm": 0,
                    },
                    
                    'LiIon_protection_alarm': {
                        "Over Voltage protection": 0,
                        "Over Cell Voltage protection": 0,
                        "Low Voltage protection": 0,
                        "Cell Low Voltage protection": 0,
                        "Charge over current protection": 0,
                        "Discharge over current protection": 0,
                        "MOSFET over temp protection": 0,
                        "Charge over Temp. protection": 0,
                        "Discharge over temperature protection": 0,
                        "Charge Low Temperature protection": 0,
                        "Discharge Low Temperature protection": 0,
                        "Low Capacity protection": 0,
                        "Short Circuit protection": 0,
                    },
                    
                    # Inverter alarms
                    'inverter_alarm_reg1': {
                        "DC Link under voltage protection": 0,
                        "DC Link over voltage protection": 0,
                        "Battery over current": 0,
                        "Output short": 0,
                        "Output Overload": 0,
                        "Fault shutdown": 0,
                        "Inverter Over temperature": 0,
                        "Ambient Over temperature": 0,
                        "pushpull Over temperature": 0,
                        "Output State fault": 0,
                        "Unit state fault": 0,
                        "AC output not ok": 0,
                        "Fan Fault": 0,
                        "DC input High": 0,
                        "DC input Low": 0,
                        "AC input Voltage High": 0,
                    },
                    
                    'inverter_alarm_reg2': {
                        "AC Input Voltage Low": 0,
                        "AC input frequency High": 0,
                        "AC input frequency Low": 0,
                        "DC Abnormal": 0,
                        "AC Abnormal": 0,
                        "Common fault": 0,
                        "Fan Fault": 0,
                    },
                    
                    # Fan alarms
                    'Fan_alarms': {
                        "Fan1_running": 0,
                        "Fan2_running": 0,
                        "Fan3_running": 0,
                        "Fan4_running": 0,
                        "Fan5_running": 0,
                        "Fan6_running": 0,
                        "Fan1_fault": 0,
                        "Fan2_fault": 0,
                        "Fan3_fault": 0,
                        "Fan4_fault": 0,
                        "Fan5_fault": 0,
                        "Fan6_fault": 0,
                    },
                    
                    # Temperature values
                    'Temperature_values': {
                        "Rack_Temperature": live_data_entries.rack_temperature_sensor,
                        "Ambient_Temperature": live_data_entries.ambient_temperature_sensor,
                        "Humidity": live_data_entries.ath_humidity_sensor,
                    }
                }

                # Extract alarm substrings
                alarm_str = live_data_entries.Alaram_status
                sys_ala_reg1 = alarm_str[6:10]
                sys_ala_reg2 = alarm_str[10:14]
                rec1 = alarm_str[14:18]
                rec2 = alarm_str[18:22]
                solar = alarm_str[22:26]
                li_Ion_warning = alarm_str[26:30]
                li_Ion_protection = alarm_str[30:34]
                inv_ala1 = alarm_str[34:38]
                inv_ala2 = alarm_str[38:42]

                # Process System Alarm Register 1
                try:
                    sys_ala_reg1_int = hex_to_int_for_alarms(sys_ala_reg1)
                    print('sys_ala_reg1-', sys_ala_reg1)
                    print('sys_ala_reg1_int-', sys_ala_reg1_int)

                    sys_alarm1_map = {
                        0x0001: "Mains Fail",
                        0x0002: "Site On Battery",
                        0x0004: "Site Battery Low",
                        0x0008: "Battery LVD",
                        0x0010: "Single Rectifier Fail",
                        0x0020: "Multiple Rectifier Fail",
                        0x0040: "System Over Load",
                        0x0080: "Mains on Battery Discharge",
                        0x0100: "Battery Cabinet High temperature",
                        0x0200: "Battery Cabinet High temperature Sensor Fail",
                        0x0400: "DC Voltage High",
                        0x0800: "Battery Fuse Fail",
                        0x1000: "Load Fuse/Load MCB fail/trip",
                        0x2000: "SPD Fail",
                        0x4000: "Cabinet Fire/Smoke",
                    }

                    for bitmask, alarm in sys_alarm1_map.items():
                        if sys_ala_reg1_int & bitmask:
                            alarm_data['system_alarm_reg1'][alarm] = 1
                except Exception as e:
                    print(f"Error processing system alarm reg1: {e}")

                # Process System Alarm Register 2
                try:
                    sys_ala_reg2_int = hex_to_int_for_alarms(sys_ala_reg2)
                    sys_alarm2_map = {
                        0x0001: "Cabinet High temperature",
                        0x0002: "Cabinet Fan Fail",
                        0x0004: "Cabinet Door Open",
                        0x0008: "Single Solar MPPT Fail",
                        0x0010: "Multiple Solar MPPT Fail",
                        0x0020: "AC Under Voltage",
                        0x0040: "AC Over Voltage",
                    }

                    for bitmask, alarm in sys_alarm2_map.items():
                        if sys_ala_reg2_int & bitmask:
                            alarm_data['system_alarm_reg2'][alarm] = 1
                except Exception as e:
                    print(f"Error processing system alarm reg2: {e}")

                # Process Rectifier 1 Alarms
                try:
                    rec1_int = hex_to_int_for_alarms(rec1)
                    rect1_map = {
                        0x0001: "AC Abnormal",
                        0x0002: "UnderVoltage",
                        0x0004: "OverVoltage",
                        0x0008: "Current Limit",
                        0x0010: "FanFail",
                        0x0020: "PFC Fail",
                        0x0040: "DCOK",
                        0x0080: "Rectifier Fail",
                        0x0100: "Rectifier Disable",
                    }

                    for bitmask, alarm in rect1_map.items():
                        if rec1_int & bitmask:
                            alarm_data['rectifier1_alarm'][alarm] = 1
                except Exception as e:
                    print(f"Error processing rectifier1 alarms: {e}")

                # Process Rectifier 2 Alarms
                try:
                    rec2_int = hex_to_int_for_alarms(rec2)
                    rect2_map = {
                        0x0001: "AC Abnormal",
                        0x0002: "UnderVoltage",
                        0x0004: "OverVoltage",
                        0x0008: "Current Limit",
                        0x0010: "FanFail",
                        0x0020: "PFC Fail",
                        0x0040: "DCOK",
                        0x0080: "Rectifier Fail",
                        0x0100: "Rectifier Disable",
                    }

                    for bitmask, alarm in rect2_map.items():
                        if rec2_int & bitmask:
                            alarm_data['rectifier2_alarm'][alarm] = 1
                except Exception as e:
                    print(f"Error processing rectifier2 alarms: {e}")

                # Process Solar Alarms
                try:
                    solar_int = hex_to_int_for_alarms(solar)
                    solar_map = {
                        0x0001: "Input Abnormal",
                        0x0002: "Under Voltage",
                        0x0004: "Over Voltage",
                        0x0008: "Current Limit",
                        0x0010: "Fan Fail",
                        0x0020: "PFC Fail",
                        0x0040: "DCOK",
                        0x0080: "Fail",
                        0x0100: "Disable",
                    }

                    for bitmask, alarm in solar_map.items():
                        if solar_int & bitmask:
                            alarm_data['solar_alarm'][alarm] = 1
                except Exception as e:
                    print(f"Error processing solar alarms: {e}")

                # Process LiIon Warning Alarms
                try:
                    liion_warning_int = hex_to_int_for_alarms(li_Ion_warning)
                    liion_warning_map = {
                        0x0001: "Batt. Over Voltage Warning",
                        0x0002: "Cell Over Voltage Warning",
                        0x0004: "Low Voltage Warning",
                        0x0008: "Low Cell Voltage Warning",
                        0x0010: "Charge Over Current Warning",
                        0x0020: "Discharge Over Current Warning",
                        0x0080: "MOSFET over Temp. Warning",
                        0x0100: "Charge Over temperature Warning",
                        0x0200: "Discharge over temperature Warning",
                        0x0400: "Charge low temperature Warning",
                        0x0800: "Discharge low temperature Warning",
                        0x1000: "Low Capacity Warning",
                        0x2000: "Low SOH Warning",
                        0x4000: "Module Isolated ALarm",
                    }

                    for bitmask, alarm in liion_warning_map.items():
                        if liion_warning_int & bitmask:
                            alarm_data['LiIon_Warning_alarm'][alarm] = 1
                except Exception as e:
                    print(f"Error processing LiIon warning alarms: {e}")

                # Process LiIon Protection Alarms
                try:
                    liion_protection_int = hex_to_int_for_alarms(li_Ion_protection)
                    liion_protection_map = {
                        0x0001: "Over Voltage protection",
                        0x0002: "Over Cell Voltage protection",
                        0x0004: "Low Voltage protection",
                        0x0008: "Cell Low Voltage protection",
                        0x0010: "Charge over current protection",
                        0x0020: "Discharge over current protection",
                        0x0080: "MOSFET over temp protection",
                        0x0100: "Charge over Temp. protection",
                        0x0200: "Discharge over temperature protection",
                        0x0400: "Charge Low Temperature protection",
                        0x0800: "Discharge Low Temperature protection",
                        0x1000: "Low Capacity protection",
                        0x2000: "Short Circuit protection",
                    }

                    for bitmask, alarm in liion_protection_map.items():
                        if liion_protection_int & bitmask:
                            alarm_data['LiIon_protection_alarm'][alarm] = 1
                except Exception as e:
                    print(f"Error processing LiIon protection alarms: {e}")

                # Process Inverter Alarm Register 1
                try:
                    inverter_alarm_reg1_int = hex_to_int_for_alarms(inv_ala1)
                    inverter_alarm_reg1_map = {
                        0x0001: "DC Link under voltage protection",
                        0x0002: "DC Link over voltage protection",
                        0x0004: "Battery over current",
                        0x0008: "Output short",
                        0x0010: "Output Overload",
                        0x0020: "Fault shutdown",
                        0x0040: "Inverter Over temperature",
                        0x0080: "Ambient Over temperature",
                        0x0100: "pushpull Over temperature",
                        0x0200: "Output State fault",
                        0x0400: "Unit state fault",
                        0x0800: "AC output not ok",
                        0x1000: "Fan Fault",
                        0x2000: "DC input High",
                        0x4000: "DC input Low",
                        0x8000: "AC input Voltage High",
                    }

                    for bitmask, alarm in inverter_alarm_reg1_map.items():
                        if inverter_alarm_reg1_int & bitmask:
                            alarm_data['inverter_alarm_reg1'][alarm] = 1
                except Exception as e:
                    print(f"Error processing inverter alarm reg1: {e}")

                # Process Inverter Alarm Register 2
                try:
                    inverter_alarm_reg2_int = hex_to_int_for_alarms(inv_ala2)
                    inverter_alarm_reg2_map = {
                        0x0001: "AC Input Voltage Low",
                        0x0002: "AC input frequency High",
                        0x0004: "AC input frequency Low",
                        0x0008: "DC Abnormal",
                        0x0010: "AC Abnormal",
                        0x0020: "Common fault",
                        0x1000: "Fan Fault",
                    }

                    for bitmask, alarm in inverter_alarm_reg2_map.items():
                        if inverter_alarm_reg2_int & bitmask:
                            alarm_data['inverter_alarm_reg2'][alarm] = 1
                except Exception as e:
                    print(f"Error processing inverter alarm reg2: {e}")

                # Process Fan Status
                try:
                    fan_feedback = live_data_entries.fan_feedback
                    fan_relay_status = live_data_entries.fan_relay_status[0:3]
                    fan_feedback_list = list(fan_feedback)
                    fan_relay_list = list(fan_relay_status)
                    relay_mapping = [0, 0, 0, 1, 1, 2]

                    for i in range(len(fan_feedback_list)):
                        feedback = fan_feedback_list[i]
                        expected = fan_relay_list[relay_mapping[i]]
                        
                        # Set fan status (1 = ON, 0 = OFF)
                        alarm_data['Fan_alarms'][f"Fan{i+1}_running"] = 1 if feedback == '1' else 0
                        
                        # Set fault status (1 = Fault, 0 = No Fault)
                        alarm_data['Fan_alarms'][f"Fan{i+1}_fault"] = 1 if feedback != expected else 0
                except Exception as e:
                    print(f"Error processing fan status: {e}")

                # Process Basic Alarms
                try:
                    # Smoke sensor
                    if live_data_entries.smoke_sensor == '1':
                        alarm_data['alarm_status']["Smoke or Fire Detected"] = 1

                    # Flood/Leakage sensor
                    if live_data_entries.leakage_sensor == '1':
                        alarm_data['alarm_status']["Flood Detected"] = 1

                    # Water Leak Voltage Status
                    if live_data_entries.Water_Leak_voltage_status == '1':
                        alarm_data['alarm_status']["Water Leakage"] = 1

                    # Temperature checks
                    try:
                        temp = float(live_data_entries.rack_temperature_sensor)
                        if not (0 <= temp <= 99):
                            alarm_data['alarm_status']["Temperature Fail"] = 1
                        if temp > 60:
                            alarm_data['alarm_status']["High Temperature"] = 1
                    except ValueError:
                        pass
                except Exception as e:
                    print(f"Error processing basic alarms: {e}")

                # Append the device's alarm report
                alarm_reports.append({
                    'DeviceID': live_data_entries.DeviceID,
                    'Alarm_Status': alarm_data['alarm_status'],
                    'Temperature_values': alarm_data['Temperature_values'],
                    'Fan_Alarms': alarm_data['Fan_alarms'],
                    'System_Alarm_Reg1': alarm_data['system_alarm_reg1'],
                    'System_Alarm_Reg2': alarm_data['system_alarm_reg2'],
                    'Rectifier1_Alarm': alarm_data['rectifier1_alarm'],
                    'Rectifier2_Alarm': alarm_data['rectifier2_alarm'],
                    'Solar_Alarm': alarm_data['solar_alarm'],
                    'LiIon_Warning_Alarm': alarm_data['LiIon_Warning_alarm'],
                    'LiIon_Protection_Alarm': alarm_data['LiIon_protection_alarm'],
                    'Inverter_Alarm_Reg1': alarm_data['inverter_alarm_reg1'],
                    'Inverter_Alarm_Reg2': alarm_data['inverter_alarm_reg2'],
                })

            except Exception as e:
                print(f"Error processing device {live_data_entries.DeviceID}: {e}")
                pass

            return Response({'Live_Alarms': alarm_reports}, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


#=======================================================================================================



@api_view(['GET'])
def get_live_alarms_updated(request):
    
    try:
        # =============================================
        # 1. PREPARE DATA AND CONFIGURATION
        # =============================================
        live_data_entries = LiveData.objects.all().only(
            'DeviceID', 'Alaram_status', 'smoke_sensor', 'leakage_sensor',
            'Water_Leak_voltage_status', 'rack_temperature_sensor', 'fan_feedback',
            'fan_relay_status', 'received_datetime'
        )

        alarm_reports = {}
        current_time = datetime.now()
        threshold_time = current_time - timedelta(minutes=5)

        # =============================================
        # 2. ALARM MAPPINGS (COMPLETE SET)
        # =============================================
        sys_alarm1_map = {
            0x0001: ("Mains Fail", 'MAJOR'),
            0x0002: ("Site On Battery", 'MINOR'),
            0x0004: ("Site Battery Low", 'CRITICAL'),
            0x0008: ("Battery LVD", 'MAJOR'),
            0x0010: ("Single Rectifier Fail", 'MINOR'),
            0x0020: ("Multiple Rectifier Fail", 'MAJOR'),
            0x0040: ("System Over Load", 'CRITICAL'),
            0x0080: ("Mains on Battery Discharge", 'CRITICAL'),
            0x0100: ("Battery Cabinet High temperature", 'MAJOR'),
            0x0200: ("Battery Cabinet High temperature Sensor Fail", 'MINOR'),
            0x0400: ("DC Voltage High", 'MAJOR'),
            0x0800: ("Battery Fuse Fail", 'MAJOR'),
            0x1000: ("Load Fuse/Load MCB fail/trip", 'MINOR'),
            0x2000: ("SPD Fail", 'MAJOR'),
            0x4000: ("Cabinet Fire/Smoke", 'CRITICAL'),
        }

        sys_alarm2_map = {
            0x0001: ("Cabinet High temperature", 'MAJOR'),
            0x0002: ("Cabinet Fan Fail", 'MINOR'),
            0x0004: ("Cabinet Door Open", 'MINOR'),
            0x0008: ("Single Solar MPPT Fail", 'MINOR'),
            0x0010: ("Multiple Solar MPPT Fail", 'MAJOR'),
            0x0020: ("AC Under Voltage", 'MAJOR'),
            0x0040: ("AC Over Voltage", 'MAJOR'),
        }

        rectifier_map = {
            0x0001: ("AC Abnormal", 'MAJOR'),
            0x0002: ("UnderVoltage", 'MAJOR'),
            0x0004: ("OverVoltage", 'MAJOR'),
            0x0008: ("Current Limit", 'MAJOR'),
            0x0010: ("FanFail", 'MINOR'),
            0x0020: ("PFC Fail", 'MAJOR'),
            0x0040: ("DCOK", 'MINOR'),
            0x0080: ("Rectifier Fail", 'MAJOR'),
            0x0100: ("Rectifier Disable", 'MINOR'),
        }

        solar_map = {
            0x0001: ("Input Abnormal", 'MAJOR'),
            0x0002: ("Under Voltage", 'MAJOR'),
            0x0004: ("Over Voltage", 'MAJOR'),
            0x0008: ("Current Limit", 'MAJOR'),
            0x0010: ("Fan Fail", 'MINOR'),
            0x0020: ("PFC Fail", 'MAJOR'),
            0x0040: ("DCOK", 'MINOR'),
            0x0080: ("Fail", 'MAJOR'),
            0x0100: ("Disable", 'MINOR'),
        }

        liion_warning_map = {
            0x0001: ("Batt. Over Voltage Warning", 'MAJOR'),
            0x0002: ("Cell Over Voltage Warning", 'MAJOR'),
            0x0004: ("Low Voltage Warning", 'MAJOR'),
            0x0008: ("Low Cell Voltage Warning", 'MAJOR'),
            0x0010: ("Charge Over Current Warning", 'MAJOR'),
            0x0020: ("Discharge Over Current Warning", 'MINOR'),
            0x0080: ("MOSFET over Temp. Warning", 'MINOR'),
            0x0100: ("Charge Over temperature Warning", 'MINOR'),
            0x0200: ("Discharge over temperature Warning", 'MINOR'),
            0x0400: ("Charge low temperature Warning", 'MINOR'),
            0x0800: ("Discharge low temperature Warning", 'MINOR'),
            0x1000: ("Low Capacity Warning", 'MINOR'),
            0x2000: ("Low SOH Warning", 'MINOR'),
            0x4000: ("Module Isolated ALarm", 'MAJOR'),
        }

        liion_protection_map = {
            0x0001: ("Over Voltage protection", 'CRITICAL'),
            0x0002: ("Over Cell Voltage protection", 'CRITICAL'),
            0x0004: ("Low Voltage protection", 'CRITICAL'),
            0x0008: ("Cell Low Voltage protection", 'CRITICAL'),
            0x0010: ("Charge over current protection", 'CRITICAL'),
            0x0020: ("Discharge over current protection", 'CRITICAL'),
            0x0080: ("MOSFET over temp protection", 'CRITICAL'),
            0x0100: ("Charge over Temp. protection", 'CRITICAL'),
            0x0200: ("Discharge over temperature protection", 'CRITICAL'),
            0x0400: ("Charge Low Temperature protection", 'CRITICAL'),
            0x0800: ("Discharge Low Temperature protection", 'CRITICAL'),
            0x1000: ("Low Capacity protection", 'MAJOR'),
            0x2000: ("Short Circuit protection", 'CRITICAL'),
        }

        inverter_map1 = {
            0x0001: ("DC Link under voltage protection", 'CRITICAL'),
            0x0002: ("DC Link over voltage protection", 'CRITICAL'),
            0x0004: ("Battery over current", 'MAJOR'),
            0x0008: ("Output short", 'CRITICAL'),
            0x0010: ("Output Overload", 'MAJOR'),
            0x0020: ("Fault shutdown", 'CRITICAL'),
            0x0040: ("Inverter Over temperature", 'MAJOR'),
            0x0080: ("Ambient Over temperature", 'MINOR'),
            0x0100: ("pushpull Over temperature", 'MAJOR'),
            0x0200: ("Output State fault", 'MAJOR'),
            0x0400: ("Unit state fault", 'CRITICAL'),
            0x0800: ("AC output not ok", 'MAJOR'),
            0x1000: ("Fan Fault", 'MINOR'),
            0x2000: ("DC input High", 'MAJOR'),
            0x4000: ("DC input Low", 'MAJOR'),
            0x8000: ("AC input Voltage High", 'MAJOR'),
        }

        inverter_map2 = {
            0x0001: ("AC Input Voltage Low", 'MAJOR'),
            0x0002: ("AC input frequency High", 'MAJOR'),
            0x0004: ("AC input frequency Low", 'MAJOR'),
            0x0008: ("DC Abnormal", 'MAJOR'),
            0x0010: ("AC Abnormal", 'MAJOR'),
            0x0020: ("Common fault", 'CRITICAL'),
            0x1000: ("Fan Fault", 'MINOR'),
        }

        # =============================================
        # 3. CORE FUNCTIONS
        # =============================================
        def get_or_create_downtime_alarm(device_id):
            """Handles UUID creation/resolution ONLY for device downtime alarms."""
            alarm, created = ActiveAlarm.objects.get_or_create(
                device_id=device_id,
                alarm_type="DEVICE_DOWNTIME",
                alarm_code="device_downtime",
                resolved=False,
                defaults={
                    'uuid_key': uuid.uuid4(),
                    'triggered_at': current_time
                }
            )
            
            if not created and alarm.resolved:
                alarm.resolved = False
                alarm.resolved_at = None
                alarm.triggered_at = current_time
                alarm.save()
                
            return {
                'uuid': str(alarm.uuid_key),
                'triggered_at': alarm.triggered_at
            }

        def resolve_downtime_alarm(device_id):
            """Resolves device downtime alarm if device comes back online."""
            try:
                alarm = ActiveAlarm.objects.get(
                    device_id=device_id,
                    alarm_type="DEVICE_DOWNTIME",
                    alarm_code="device_downtime",
                    resolved=False
                )
                alarm.resolved = True
                alarm.resolved_at = current_time
                alarm.save()
                return True
            except ActiveAlarm.DoesNotExist:
                return False

        def get_alarm_id(device_id, alarm_type, alarm_code):
            """Gets existing alarm UUID from database."""
            alarm = ActiveAlarm.objects.get(
                device_id=device_id,
                alarm_type=alarm_type,
                alarm_code=alarm_code,
                resolved=False,
            )
            return {
                'uuid': str(alarm.uuid_key),
                'triggered_at': alarm.triggered_at
            }

        def process_alarms(hex_str, alarm_map, alarm_type='SYSTEM'):
            active_alarms = []
            try:
                reg_int = int(hex_str, 16) if hex_str else 0
                for bitmask, (alarm_name, severity) in alarm_map.items():
                    if reg_int & bitmask:
                        alarm_code = f"{alarm_type}_{hex(bitmask)[2:].upper()}"
                        alarm_info = get_alarm_id(entry.DeviceID, alarm_type, alarm_code)
                        
                        active_alarms.append({
                            'id': alarm_info['uuid'],
                            'resource': alarm_type.lower(),
                            'alarm description': f"[{alarm_type}] {alarm_name}",
                            'alarm triggered timestamp': alarm_info['triggered_at'].strftime('%Y-%m-%dT%H:%M:%S'),
                            'alarm severity': severity,
                            'state': f"StateName{entry.DeviceID}",
                            'circle': f"CircleName{entry.DeviceID}",
                            'site': f"SiteName{entry.DeviceID}",
                            "alert_acknowledged": AcknowledgedAlarm.objects.filter(alarm_id=alarm_info['uuid']).exists(),
                            'alarm_category': 'service',
                            'threshold': f'{alarm_type} alarm bit == 1'
                            
                        })
            except Exception as e:
                print(f"Error processing {alarm_type} alarms: {e}")
            return active_alarms

        # =============================================
        # 4. MAIN PROCESSING
        # =============================================
        # First pass: Resolve downtime alarms for online devices
        online_devices = set()
        for entry in live_data_entries:
            if entry.received_datetime and entry.received_datetime >= threshold_time:
                online_devices.add(entry.DeviceID)
                resolve_downtime_alarm(entry.DeviceID)

        # Second pass: Generate alarms
        for entry in live_data_entries:
            try:
                device_key = entry.DeviceID
                alarm_list = []
                
                # A) DEVICE DOWNTIME ALARM
                if entry.received_datetime is None or entry.received_datetime < threshold_time:
                    alarm_info = get_or_create_downtime_alarm(entry.DeviceID)
                    downtime_minutes = (current_time - (entry.received_datetime or current_time)).total_seconds() / 60
                    
                    alarm_list.append({
                        'id': alarm_info['uuid'],
                        'resource': "device",
                        'alarm description': f"[DEVICE] Device not reporting for {downtime_minutes:.1f} minutes",
                        'alarm triggered timestamp': alarm_info['triggered_at'].strftime('%Y-%m-%dT%H:%M:%S'),
                        'alarm severity': 'CRITICAL',
                        'state': f"StateName{entry.DeviceID}",
                        'circle': f"CircleName{entry.DeviceID}",
                        'site': f"SiteName{entry.DeviceID}",
                        "alert_acknowledged": AcknowledgedAlarm.objects.filter(alarm_id=alarm_info['uuid']).exists(),
                        'alarm_category': 'device',
                        "maintenance" : is_device_under_maintenance(entry.DeviceID),
                        'threshold': 'Downtime > 5 minutes',
                    })

                # B) SERVICE ALARMS (only if device is online)
                if entry.received_datetime and entry.received_datetime >= threshold_time:
                    # Basic Sensors
                    if entry.smoke_sensor == '1':
                        alarm_info = get_alarm_id(entry.DeviceID, "SMOKE_DETECTED", "smoke_sensor")
                        alarm_list.append({
                            'id': alarm_info['uuid'],
                            'resource': "smoke_sensor",
                            'alarm description': "[SMOKE] Smoke or Fire Detected",
                            'alarm triggered timestamp': alarm_info['triggered_at'].strftime('%Y-%m-%dT%H:%M:%S'),
                            'alarm severity': 'CRITICAL',
                            'state': f"StateName{entry.DeviceID}",
                            'circle': f"CircleName{entry.DeviceID}",
                            'site': f"SiteName{entry.DeviceID}",
                            "alert_acknowledged": AcknowledgedAlarm.objects.filter(alarm_id=alarm_info['uuid']).exists(),
                            'alarm_category': 'service',
                            'threshold': f'smoke sensor alarm bit == 1'
                        })

                    if entry.leakage_sensor == '1':
                        alarm_info = get_alarm_id(entry.DeviceID, "FLOOD_DETECTED", "leakage_sensor")
                        alarm_list.append({
                            'id': alarm_info['uuid'],
                            'resource': "leakage_sensor",
                            'alarm description': "[FLOOD] Flood Detected",
                            'alarm triggered timestamp': alarm_info['triggered_at'].strftime('%Y-%m-%dT%H:%M:%S'),
                            'alarm severity': 'CRITICAL',
                            'state': f"StateName{entry.DeviceID}",
                            'circle': f"CircleName{entry.DeviceID}",
                            'site': f"SiteName{entry.DeviceID}",
                            "alert_acknowledged": AcknowledgedAlarm.objects.filter(alarm_id=alarm_info['uuid']).exists(),
                            'alarm_category': 'service',
                            'threshold': f'leakage_sensor alarm bit == 1'
                        })

                    if entry.Water_Leak_voltage_status == '1':
                        alarm_info = get_alarm_id(entry.DeviceID, "WATER_LEAK", "water_leak")
                        alarm_list.append({
                            'id': alarm_info['uuid'],
                            'resource': "water_leak",
                            'alarm description': "[LEAK] Water Leakage Detected",
                            'alarm triggered timestamp': alarm_info['triggered_at'].strftime('%Y-%m-%dT%H:%M:%S'),
                            'alarm severity': 'CRITICAL',
                            'state': f"StateName{entry.DeviceID}",
                            'circle': f"CircleName{entry.DeviceID}",
                            'site': f"SiteName{entry.DeviceID}",
                            "alert_acknowledged": AcknowledgedAlarm.objects.filter(alarm_id=alarm_info['uuid']).exists(),
                            'alarm_category': 'service',
                            'threshold': 'Water Leak Voltage < 2V'
                        })

                    # Temperature Sensor
                    try:
                        temp = float(entry.rack_temperature_sensor)
                        if not (0 < temp <= 99):
                            alarm_info = get_alarm_id(entry.DeviceID, "TEMP_FAIL", "rack_temp")
                            alarm_list.append({
                                'id': alarm_info['uuid'],
                                'resource': "rack_temp",
                                'alarm description': "[TEMP] Temperature Sensor Fail",
                                'alarm triggered timestamp': alarm_info['triggered_at'].strftime('%Y-%m-%dT%H:%M:%S'),
                                'alarm severity': 'CRITICAL',
                                'state': f"StateName{entry.DeviceID}",
                                'circle': f"CircleName{entry.DeviceID}",
                                'site': f"SiteName{entry.DeviceID}",
                                "alert_acknowledged": AcknowledgedAlarm.objects.filter(alarm_id=alarm_info['uuid']).exists(),
                                'alarm_category': 'service',
                                'threshold': 'rack_temperature < 0 or rack_temperature > 99'
                            })
                        elif temp > 60:
                            alarm_info = get_alarm_id(entry.DeviceID, "HIGH_TEMP", "rack_temp")
                            alarm_list.append({
                                'id': alarm_info['uuid'],
                                'resource': "rack_temp",
                                'alarm description': f"[TEMP] High Temperature ({temp}°C)",
                                'alarm triggered timestamp': alarm_info['triggered_at'].strftime('%Y-%m-%dT%H:%M:%S'),
                                'alarm severity': 'CRITICAL' if temp > 70 else 'MAJOR',
                                'state': f"StateName{entry.DeviceID}",
                                'circle': f"CircleName{entry.DeviceID}",
                                'site': f"SiteName{entry.DeviceID}",
                                "alert_acknowledged": AcknowledgedAlarm.objects.filter(alarm_id=alarm_info['uuid']).exists(),
                                'alarm_category': 'service',
                                'threshold': 'rack_temperature > 60'
                            })
                    except (ValueError, TypeError):
                        pass

                    # Fan Status
                    try:
                        fan_feedback = entry.fan_feedback
                        fan_relay_status = entry.fan_relay_status[0:3]
                        fan_feedback_list = list(fan_feedback)
                        fan_relay_list = list(fan_relay_status)
                        relay_mapping = [0, 0, 0, 1, 1, 2]

                        for i in range(len(fan_feedback_list)):
                            feedback = fan_feedback_list[i]
                            expected = fan_relay_list[relay_mapping[i]]
                            
                            if feedback != expected:
                                alarm_info = get_alarm_id(entry.DeviceID, f"FAN_FAIL_{i+1}", f"fan_{i+1}")
                                alarm_list.append({
                                    'id': alarm_info['uuid'],
                                    'resource': f"fan_{i+1}",
                                    'alarm description': f"[FAN] Fan {i+1} not working",
                                    'alarm triggered timestamp': alarm_info['triggered_at'].strftime('%Y-%m-%dT%H:%M:%S'),
                                    'alarm severity': 'MINOR',
                                    'state': f"StateName{entry.DeviceID}",
                                    'circle': f"CircleName{entry.DeviceID}",
                                    'site': f"SiteName{entry.DeviceID}",
                                    "alert_acknowledged": AcknowledgedAlarm.objects.filter(alarm_id=alarm_info['uuid']).exists(),
                                    'alarm_category': 'service',
                                    'threshold': f'fan feedback alarm bit == 1'
                                })
                    except Exception:
                        pass

                    # Complex Alarms from Alaram_status
                    if entry.Alaram_status:
                        alarm_str = entry.Alaram_status
                        
                        # Extract alarm substrings
                        sys_ala_reg1 = alarm_str[6:10]
                        sys_ala_reg2 = alarm_str[10:14]
                        rec1 = alarm_str[14:18]
                        rec2 = alarm_str[18:22]
                        solar = alarm_str[22:26]
                        li_Ion_warning = alarm_str[26:30]
                        li_Ion_protection = alarm_str[30:34]
                        inv_ala1 = alarm_str[34:38]
                        inv_ala2 = alarm_str[38:42]

                        # Process all complex alarms
                        alarm_list.extend(process_alarms(sys_ala_reg1, sys_alarm1_map, 'SYSTEM',))
                        alarm_list.extend(process_alarms(sys_ala_reg2, sys_alarm2_map, 'SYSTEM'))
                        if rec1 != '0000':
                            alarm_list.extend(process_alarms(rec1, rectifier_map, 'RECTIFIER_1'))
                        if rec2 != '0000':
                            alarm_list.extend(process_alarms(rec2, rectifier_map, 'RECTIFIER_2'))
                        alarm_list.extend(process_alarms(solar, solar_map, 'SOLAR'))
                        alarm_list.extend(process_alarms(li_Ion_warning, liion_warning_map, 'LIION_WARNING'))
                        alarm_list.extend(process_alarms(li_Ion_protection, liion_protection_map, 'LIION_PROTECTION'))
                        alarm_list.extend(process_alarms(inv_ala1, inverter_map1, 'INVERTER'))
                        alarm_list.extend(process_alarms(inv_ala2, inverter_map2, 'INVERTER'))

                # Add to final report
                if alarm_list:
                    alarm_reports.setdefault(device_key, []).extend(alarm_list)

            except Exception as e:
                print(f"Error processing device {entry.DeviceID}: {e}")
                continue

        # =============================================
        # 5. FILTER BY QUERY PARAMETER (IF PROVIDED)
        # =============================================

        # Get the value of 'alarm_category' from query parameters (e.g., ?alarm_category=service)
        category_filter = request.GET.get("alarm_category")

        if category_filter:
            # If a filter is provided, create a filtered version of the alarm_reports dictionary
            filtered_alarm_reports = {}

            # Iterate through all devices and their alarms
            for device_id, alarms in alarm_reports.items():
                # Filter only those alarms that match the category (case-insensitive match)
                filtered = [alarm for alarm in alarms if alarm.get("alarm_category", "").lower() == category_filter.lower()]

                # If any alarms matched, include them in the filtered results
                if filtered:
                    filtered_alarm_reports[device_id] = filtered

            # Return only filtered results based on category
            return Response(filtered_alarm_reports, status=status.HTTP_200_OK)

        # If no filter provided, return all alarms for all categories
        return Response(alarm_reports, status=status.HTTP_200_OK)
        
    except Exception as e:
        error_time = datetime.now()
        
        return Response({
            'error': str(e),
            'timestamp': error_time.isoformat(),
           
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


#=======================================================================================================


class AllDevicesAlarmGroupedAPIDatewise(APIView):
    """
    Optimized API to fetch alarm history for one device.
    """

    def get(self, request):
        # Initialize the dictionary to group results
        all_alarms = defaultdict(list)

        # Extract query parameters
        fromdate = request.GET.get('fromdate')       # Expected: YYYY-MM-DD
        todate = request.GET.get('todate')           # Expected: YYYY-MM-DD
        device_id = request.GET.get('device_id')     # e.g., 1001
        limit = request.GET.get('limit')             # Optional: ?limit=1000

        # Basic validation of required params
        if not device_id or not fromdate or not todate:
            return Response({'error': 'Please pass device_id, fromdate, and todate'},
                            status=status.HTTP_400_BAD_REQUEST)

        # Validate and format date range
        try:
            datetime.strptime(fromdate, '%Y-%m-%d')
            datetime.strptime(todate, '%Y-%m-%d')
        except ValueError:
            return Response({'error': 'Invalid date format'},
                            status=status.HTTP_400_BAD_REQUEST)

        # Add full time range for each date
        from_datetime = f"{fromdate} 00:00:00"
        to_datetime = f"{todate} 23:59:59"

        # Construct table name dynamically
        table_name = f"tbl_alarm_{device_id}"

        # Define a static column list (as constant string for speed)
        select_columns = (
            "datetime, leakage_sens, rack_temp_sens, ambient_temp_sens, smoke_sens, ath_humi_sens, "
            "Water_Leak_voltage, Water_Leak_voltage_status, door_sensor, door_lock_sensor, "
            "fan_relay_status, fan_feedback, master_key_lock_open, wrong_password_system_locked, "
            "Batterydata_battery_voltage_decimal_final"
        )

        # Build base query
        query = f"""
            SELECT {select_columns}
            FROM {table_name}
            WHERE datetime BETWEEN %s AND %s
            ORDER BY datetime DESC
        """

        # Add limit clause if requested
        params = [from_datetime, to_datetime]
        if limit and limit.isdigit():
            query += f" LIMIT %s"
            params.append(int(limit))

        try:
            with connection.cursor() as cursor:
                # Execute optimized parameterized query
                cursor.execute(query, params)

                # Get column names from cursor metadata
                columns = [col[0] for col in cursor.description]

                # Fetch rows in one go
                rows = cursor.fetchall()

                # Optimized row-to-dict conversion using zip
                # all_alarms[str(device_id)] = [dict(zip(columns, row)) for row in rows]

                # Optimized row-to-dict conversion with datetime formatting
                formatted_rows = []
                
                for row in rows:
                    row_dict = dict(zip(columns, row))  # Convert row tuple to dict using column names
                    
                    # If 'datetime' key exists and is a datetime object, format it
                    if isinstance(row_dict.get('datetime'), datetime):
                        # Convert datetime object to string without microseconds
                        row_dict['datetime'] = row_dict['datetime'].strftime('%Y-%m-%dT%H:%M:%S')
                
                    # Append the formatted row dict to the list
                    formatted_rows.append(row_dict)
                
                # Assign the formatted data to device_id key in the response
                all_alarms[str(device_id)] = formatted_rows

        except Exception as e:
            return Response({'error': f'Database error: {str(e)}'},
                            status=status.HTTP_400_BAD_REQUEST)

        # Return the final response
        return Response(all_alarms, status=status.HTTP_200_OK)


#=======================================================================================================



# class DeviceAvailabilityAPIView(APIView):
#     def get(self, request):
#         try:
#             # Step 1: Parse startdatetime if given, else use last 24 hours
#             start_datetime_str = request.query_params.get('startdatetime')

#             if start_datetime_str:
#                 from_datetime = datetime.strptime(start_datetime_str, '%Y-%m-%dT%H:%M:%S')
#                 to_datetime = from_datetime + timedelta(hours=24)
#             else:
#                 to_datetime = datetime.now()
#                 from_datetime = to_datetime - timedelta(hours=24)

#             # Convert to string for SQL query usage
#             from_str = from_datetime.strftime('%Y-%m-%d %H:%M:%S')
#             to_str = to_datetime.strftime('%Y-%m-%d %H:%M:%S')

#             results = []  # Final list of results per device

#             # Step 2: Get all alarm tables
#             with connection.cursor() as cursor:
#                 cursor.execute("SHOW TABLES")
#                 tables = [row[0] for row in cursor.fetchall()]

#             # Step 3: Process each alarm table for availability
#             def process_table(table_name):
#                 match = re.match(r"tbl_alarm_(\d+)", table_name)
#                 if not match:
#                     return None  # Skip non-matching tables

#                 device_id = match.group(1)

#                 try:
#                     # --- Step 3.1: Calculate availability from alarm data ---
#                     with connection.cursor() as cursor:
#                         cursor.execute(f"""
#                             SELECT DISTINCT DATE_FORMAT(datetime, '%%Y-%%m-%%d %%H:%%i')
#                             FROM {table_name}
#                             WHERE datetime BETWEEN %s AND %s
#                         """, [from_str, to_str])

#                         rows = cursor.fetchall()
#                         unique_minutes = len(rows)
#                         available_minutes = min(unique_minutes, 1440)  # Max 1440 in 24hr
#                         availability_percent = (available_minutes / 1440) * 100

#                     # --- Step 3.2: Calculate downtime from DeviceMaintainenceRecords ---
#                     maintenance_qs = DeviceMaintainenceRecords.objects.filter(
#                         DeviceID=device_id,
#                         downtime_start__lt=to_datetime,
#                         downtime_end__gt=from_datetime
#                     )

#                     total_downtime_minutes = 0  # Total downtime duration

#                     for record in maintenance_qs:
#                         # Find the overlap period between maintenance and requested range
#                         overlap_start = max(from_datetime, record.downtime_start)
#                         overlap_end = min(to_datetime, record.downtime_end)

#                         # Calculate overlap in minutes
#                         downtime_duration = (overlap_end - overlap_start).total_seconds() / 60.0
#                         total_downtime_minutes += downtime_duration


#                     # Round downtime to 2 decimal places
#                     downtime_percentage = round((total_downtime_minutes / 1440) * 100, 2)


#                     # --- Step 3.3: Return combined info for the device ---
#                     return {
#                         "device_id": device_id,
#                         "total_availability": round(availability_percent, 2),
#                         "maintenance_percentage": downtime_percentage,

#                     }

#                 except Exception as e:
#                     # Return error info if something fails for this device
#                     return {
#                         "device_id": device_id,
#                         "error": str(e),
#                     }

#             # Step 4: Parallel processing for all alarm tables
#             with ThreadPoolExecutor(max_workers=10) as executor:
#                 processed = executor.map(process_table, [t for t in tables if t.startswith("tbl_alarm_")])

#             # Step 5: Collect valid results
#             for entry in processed:
#                 if entry:
#                     results.append(entry)

#             # Format final metadata and response
#             response_data = {
#                 "generated_at": datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),  # Current time in ISO format
#                 "time_range": {
#                     "start": from_datetime.strftime('%Y-%m-%dT%H:%M:%S'),  # Start time of analysis
#                     "end": to_datetime.strftime('%Y-%m-%dT%H:%M:%S')       # End time of analysis
#                 },
#                 "availability": results  # Device availability + downtime details
#             }
            
#             # Return final structured response
#             return Response(response_data, status=status.HTTP_200_OK)

#         except Exception as e:
#             return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)




# import re
# from datetime import datetime, timedelta
# from concurrent.futures import ThreadPoolExecutor

# from django.db import connection
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status

# class DeviceAvailabilityAPIView(APIView):
#     def get(self, request):
#         try:
#             # Step 1: Parse startdatetime if given, else use last 24 hours
#             start_datetime_str = request.query_params.get('startdatetime')

#             if start_datetime_str:
#                 # Parse startdatetime string into datetime object (assumed format)
#                 from_datetime = datetime.strptime(start_datetime_str, '%Y-%m-%dT%H:%M:%S')
#                 to_datetime = from_datetime + timedelta(hours=24)
#             else:
#                 # Default to last 24 hours from current time
#                 to_datetime = datetime.now()
#                 from_datetime = to_datetime - timedelta(hours=24)

#             # Format datetime objects as strings for SQL queries
#             from_str = from_datetime.strftime('%Y-%m-%d %H:%M:%S')
#             to_str = to_datetime.strftime('%Y-%m-%d %H:%M:%S')

#             results = []  # This will store availability data for all devices

#             # Step 2: Fetch all tables once to minimize DB hits
#             with connection.cursor() as cursor:
#                 cursor.execute("SHOW TABLES")
#                 tables = [row[0] for row in cursor.fetchall()]

#             # Filter tables starting with 'tbl_alarm_'
#             alarm_tables = [t for t in tables if t.startswith('tbl_alarm_')]

#             # Step 3: Pre-fetch all maintenance records for devices in the date range at once
#             # Extract all device_ids from alarm tables
#             device_ids = [re.match(r"tbl_alarm_(\d+)", t).group(1) for t in alarm_tables if re.match(r"tbl_alarm_(\d+)", t)]

#             # Bulk query maintenance records for all relevant devices and time ranges
#             maintenance_records = DeviceMaintainenceRecords.objects.filter(
#                 DeviceID__in=device_ids,
#                 downtime_start__lt=to_datetime,
#                 downtime_end__gt=from_datetime
#             ).values('DeviceID', 'downtime_start', 'downtime_end')

#             # Organize maintenance records by device_id for quick lookup
#             maintenance_dict = {}
#             for rec in maintenance_records:
#                 maintenance_dict.setdefault(rec['DeviceID'], []).append(rec)

#             def process_table(table_name):
#                 # Match table name to extract device id
#                 match = re.match(r"tbl_alarm_(\d+)", table_name)
#                 if not match:
#                     return None  # Skip tables not matching pattern

#                 device_id = match.group(1)

#                 try:
#                     # Step 3.1: Query unique minute-level timestamps in the date range
#                     with connection.cursor() as cursor:
#                         # Use DATE_FORMAT to group by minute, only fetch distinct minute timestamps
#                         cursor.execute(f"""
#                             SELECT COUNT(DISTINCT DATE_FORMAT(datetime, '%%Y-%%m-%%d %%H:%%i'))
#                             FROM {table_name}
#                             WHERE datetime BETWEEN %s AND %s
#                         """, [from_str, to_str])

#                         unique_minutes = cursor.fetchone()[0]  # Get count directly from DB

#                     # Calculate availability percentage capped at 1440 minutes (24 hours)
#                     available_minutes = min(unique_minutes, 1440)
#                     availability_percent = (available_minutes / 1440) * 100

#                     # Step 3.2: Calculate total downtime minutes from pre-fetched maintenance records
#                     total_downtime_minutes = 0
#                     for record in maintenance_dict.get(device_id, []):
#                         # Calculate overlap between maintenance downtime and requested time window
#                         overlap_start = max(from_datetime, record['downtime_start'])
#                         overlap_end = min(to_datetime, record['downtime_end'])

#                         # Only add positive overlaps
#                         if overlap_end > overlap_start:
#                             downtime_duration = (overlap_end - overlap_start).total_seconds() / 60.0
#                             total_downtime_minutes += downtime_duration

#                     # Downtime percentage rounded to 2 decimals
#                     downtime_percentage = round((total_downtime_minutes / 1440) * 100, 2)

#                     # Step 3.3: Return results dictionary for this device
#                     return {
#                         "device_id": device_id,
#                         "total_availability": round(availability_percent, 2),
#                         "maintenance_percentage": downtime_percentage,
#                     }

#                 except Exception as e:
#                     # On error, return error details with device id
#                     return {
#                         "device_id": device_id,
#                         "error": str(e),
#                     }

#             # Step 4: Use ThreadPoolExecutor to parallelize queries for speed
#             with ThreadPoolExecutor(max_workers=10) as executor:
#                 processed = executor.map(process_table, alarm_tables)

#             # Step 5: Collect all valid results into a list
#             for entry in processed:
#                 if entry:
#                     results.append(entry)

#             # Step 6: Prepare and return response
#             response_data = {
#                 "generated_at": datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
#                 "time_range": {
#                     "start": from_datetime.strftime('%Y-%m-%dT%H:%M:%S'),
#                     "end": to_datetime.strftime('%Y-%m-%dT%H:%M:%S'),
#                 },
#                 "availability": results,
#             }

#             return Response(response_data, status=status.HTTP_200_OK)

#         except Exception as e:
#             # Catch all unexpected errors and return 500 error with message
#             return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


import re
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

from django.db import connection, reset_queries
from django.core.cache import cache
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

CACHE_TTL = 600  # Cache for 10 minutes

class DeviceAvailabilityAPIView(APIView):
    def get(self, request):
        try:
            # Parse startdatetime if given, else last 24 hours
            start_datetime_str = request.query_params.get('startdatetime')

            if start_datetime_str:
                from_datetime = datetime.strptime(start_datetime_str, '%Y-%m-%dT%H:%M:%S')
                to_datetime = from_datetime + timedelta(hours=24)
            else:
                to_datetime = datetime.now()
                from_datetime = to_datetime - timedelta(hours=24)

            from_str = from_datetime.strftime('%Y-%m-%d %H:%M:%S')
            to_str = to_datetime.strftime('%Y-%m-%d %H:%M:%S')

            cache_key = f"device_availability_all_{from_str}_{to_str}"
            cached_response = cache.get(cache_key)
            if cached_response:
                return Response(cached_response, status=status.HTTP_200_OK)

            # Get all tables once
            with connection.cursor() as cursor:
                cursor.execute("SHOW TABLES")
                tables = [row[0] for row in cursor.fetchall()]

            alarm_tables = [t for t in tables if t.startswith('tbl_alarm_')]
            device_ids = [re.match(r"tbl_alarm_(\d+)", t).group(1) for t in alarm_tables if re.match(r"tbl_alarm_(\d+)", t)]

            # Pre-fetch maintenance records in bulk
            maintenance_records = DeviceMaintainenceRecords.objects.filter(
                DeviceID__in=device_ids,
                downtime_start__lt=to_datetime,
                downtime_end__gt=from_datetime
            ).values('DeviceID', 'downtime_start', 'downtime_end')

            maintenance_dict = {}
            for rec in maintenance_records:
                maintenance_dict.setdefault(rec['DeviceID'], []).append(rec)

            def process_table(table_name):
                match = re.match(r"tbl_alarm_(\d+)", table_name)
                if not match:
                    return None
                device_id = match.group(1)

                try:
                    with connection.cursor() as cursor:
                        cursor.execute(f"""
                            SELECT COUNT(DISTINCT DATE_FORMAT(datetime, '%%Y-%%m-%%d %%H:%%i'))
                            FROM {table_name}
                            WHERE datetime BETWEEN %s AND %s
                        """, [from_str, to_str])
                        unique_minutes = cursor.fetchone()[0]

                    available_minutes = min(unique_minutes, 1440)
                    availability_percent = (available_minutes / 1440) * 100

                    total_downtime_minutes = 0
                    for record in maintenance_dict.get(device_id, []):
                        overlap_start = max(from_datetime, record['downtime_start'])
                        overlap_end = min(to_datetime, record['downtime_end'])
                        if overlap_end > overlap_start:
                            downtime_duration = (overlap_end - overlap_start).total_seconds() / 60.0
                            total_downtime_minutes += downtime_duration

                    downtime_percentage = round((total_downtime_minutes / 1440) * 100, 2)

                    return {
                        "device_id": device_id,
                        "total_availability": round(availability_percent, 2),
                        "maintenance_percentage": downtime_percentage,
                    }

                except Exception as e:
                    return {"device_id": device_id, "error": str(e)}

            # Use ThreadPoolExecutor for parallel DB queries
            with ThreadPoolExecutor(max_workers=10) as executor:
                processed = executor.map(process_table, alarm_tables)

            results = [res for res in processed if res]

            # Prepare response data
            response_data = {
                "generated_at": datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
                "time_range": {
                    "start": from_datetime.strftime('%Y-%m-%dT%H:%M:%S'),
                    "end": to_datetime.strftime('%Y-%m-%dT%H:%M:%S'),
                },
                "availability": results,
            }

            # Cache the full response for subsequent requests
            cache.set(cache_key, response_data, CACHE_TTL)

            # Close DB connections cleanly
            connection.close()
            reset_queries()

            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


        
#=======================================================================================================


@api_view(['POST'])
def acknowledge_alarm(request):
    """
    API to acknowledge a specific alarm by alarm_id.
    Payload: { "alarm_id": "1001::SYSTEM::0040::20250703123000" }
    """
    try:
        alarm_id = request.data.get("alarm_id")

        if not alarm_id:
            return Response({"error": "alarm_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Step 3: Validate and convert alarm_id to UUID format
            alarm_uuid = uuid.UUID(alarm_id)
        except ValueError:
            # If alarm_id is not a valid UUID, return 400 Bad Request
            return Response({"error": "Invalid UUID format for alarm_id."}, status=status.HTTP_400_BAD_REQUEST)


        if not ActiveAlarm.objects.filter(uuid_key=alarm_uuid,resolved=False).exists():
            return Response({"error": f"alarm_id '{alarm_id}' not found in active alarms."},
                            status=status.HTTP_404_NOT_FOUND)



        # Save the alarm_id to DB if not already acknowledged
        obj, created = AcknowledgedAlarm.objects.get_or_create(alarm_id=alarm_id)

        if created:
            return Response({"message": f"Alarm {alarm_id} acknowledged."}, status=status.HTTP_200_OK)
        else:
            return Response({"message": f"Alarm {alarm_id} was already acknowledged."}, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    

#=======================================================================================================


@api_view(['GET'])
def metrics_info_api(request):
    """
    API that returns a list of metrics with their names, units, and datatypes.
    """

    # Define the list of metrics with their custom units and datatypes
    metrics_info = [
        {"metric": "DeviceID", "unit": "", "datatype": "string"},
        
        {"metric": "packet_datetime", "unit": "", "datatype": "string"},
        
        {"metric": "leakage_sensor", "unit": "", "datatype": "bool"},
        
        {
            "metric": "rack_temp",
            "unit": "°C",
            "datatype": "float",
            "thresholds": {
            "MAJOR": "rack_temp > 60",
            "CRITICAL": "rack_temp > 70"
        }
        },
        
        {"metric": "ambient_temp", "unit": "°C", "datatype": "float"},
        
        {"metric": "smoke_sensor", "unit": "", "datatype": "bool"},
        
        {"metric": "ath_humidity_sensor", "unit": "%", "datatype": "float"},
        
        {"metric": "Water_Leak_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "Water_Leak_voltage_status", "unit": "", "datatype": "bool"},

        {
            "metric": "Water_Leak_voltage_status",
            "unit": "",
            "datatype": "bool",
            "thresholds": {
            "CRITICAL": "Water_Leak_voltage < 2 V",
        }
        },
        
        {"metric": "ath_temperature_sensor", "unit": "°C", "datatype": "float"},
        
        {"metric": "door_sensor", "unit": "", "datatype": "bool"},
        
        {"metric": "door_lock_sensor", "unit": "", "datatype": "bool"},
        
        {"metric": "fan_relay_status", "unit": "", "datatype": "string"},
        
        {"metric": "fan_feedback", "unit": "", "datatype": "string"},
        
        {"metric": "relay_auxillary", "unit": "", "datatype": "string"},
        
        {"metric": "master_key_lock_open", "unit": "", "datatype": "bool"},
        
        {"metric": "wrong_password_system_locked", "unit": "", "datatype": "bool"},
        
        {"metric": "poweroff_accessed_userpwd", "unit": "", "datatype": "string"},
        
        {"metric": "inv_serial_num", "unit": "", "datatype": "string"},
        
        {"metric": "inv_status", "unit": "", "datatype": "int"},
        
        {"metric": "inv_ac_op_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "inv_current", "unit": "A", "datatype": "float"},
        
        {"metric": "inv_dc_ip_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "inv_temp", "unit": "°C", "datatype": "float"},
        
        {"metric": "Batterydata_battery_current", "unit": "A", "datatype": "float"},
        
        {"metric": "Batterydata_battery_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "Batterydata_Battery_soc", "unit": "%", "datatype": "float"},
        
        {"metric": "Batterydata_battery_soh", "unit": "%", "datatype": "float"},
        
        {"metric": "Batterydata_cell_min_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "Batterydata_cell_max_volatge", "unit": "V", "datatype": "float"},
        
        {"metric": "Batterydata_cell_max_temp", "unit": "°C", "datatype": "float"},
        
        {"metric": "Batterydata_cycles_count", "unit": "", "datatype": "int"},
        
        {"metric": "Batterydata_Total_battery_capcity", "unit": "Ah", "datatype": "float"},
        
        {"metric": "Battery_data_battery_bank_estimated_backup_time", "unit": "hours", "datatype": "float"},
        
        {"metric": "Battery_data_module_remaining_ah", "unit": "Ah", "datatype": "float"},
        
        {"metric": "Battery_data_battery_status", "unit": "", "datatype": "int"},
        
        {"metric": "Rectifier1_Ac_input_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "Rectifier1_Ac_input_Current", "unit": "A", "datatype": "float"},
        
        {"metric": "Rectifier1_AC_Frequency", "unit": "Hz", "datatype": "float"},
        
        {"metric": "Rectifier1_Status", "unit": "", "datatype": "int"},
        
        {"metric": "Rectifier1_DC_Output_Voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "Rectifier1_DC_Output_Current", "unit": "A", "datatype": "float"},
        
        {"metric": "Rectifier1_Ambient_Temperature", "unit": "°C", "datatype": "float"},
        
        {"metric": "Rectifier1_Delta_Temperature", "unit": "°C", "datatype": "float"},
        
        {"metric": "Rectifier1_HWGrpId_Ver_Rev", "unit": "", "datatype": "string"},
        
        {"metric": "Rectifier1_Serial_num", "unit": "", "datatype": "string"},
        
        {"metric": "Rectifier2_Ac_input_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "Rectifier2_Ac_input_Current", "unit": "A", "datatype": "float"},
        
        {"metric": "Rectifier2_AC_Frequency", "unit": "Hz", "datatype": "float"},
        
        {"metric": "Rectifier2_Status", "unit": "", "datatype": "int"},
        
        {"metric": "Rectifier2_DC_Output_Voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "Rectifier2_DC_Output_Current", "unit": "A", "datatype": "float"},
        
        {"metric": "Rectifier2_Ambient_Temperature", "unit": "°C", "datatype": "float"},
        
        {"metric": "Rectifier2_Delta_Temperature", "unit": "°C", "datatype": "float"},
        
        {"metric": "Rectifier2_HWGrpId_Ver_Rev", "unit": "", "datatype": "string"},
        
        {"metric": "Rectifier2_Serial_num", "unit": "", "datatype": "string"},
        
        {"metric": "solar_ip_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "solar_ip_current", "unit": "A", "datatype": "float"},
        
        {"metric": "solar_status", "unit": "", "datatype": "int"},
        
        {"metric": "solar_dc_op_voltage", "unit": "V", "datatype": "float"},
        
        {"metric": "solar_dc_op_current", "unit": "A", "datatype": "float"},
        
        {"metric": "solar_ambient_temp", "unit": "°C", "datatype": "float"},
        
        {"metric": "solar_delta_temp", "unit": "°C", "datatype": "float"},
        
        {"metric": "solar_HWGrpId_Ver_Rev", "unit": "", "datatype": "string"},
        
        {"metric": "solar_serial_num", "unit": "", "datatype": "string"},
    ]

    # Return the list of metric dictionaries as a JSON response
    return Response(metrics_info, status=200)


#=======================================================================================================

# #old
# @api_view(['POST'])
# def device_downtime_or_maintainence(request):
#     """
#     API to device_downtime_or_maintainence.
#     Payload: 
#     {
#         "device_id": "DEVICE_UNIQUE_ID",
#         "downtime_start": "2025-07-24T10:00:00Z",
#         "downtime_end": "2025-07-24T14:00:00Z",
#         "reason": "Firmware upgrade activity",
#         "initiated_by": "OEM|SNOC"
#     }
#     """
#     try:
#         # Step 1: Extract payload
#         device_id = request.data.get("device_id")
#         downtime_start = request.data.get("downtime_start")
#         downtime_end = request.data.get("downtime_end")
#         reason = request.data.get("reason")
#         initiated_by = request.data.get("initiated_by")

#         # Step 2: Validate
#         if not device_id:
#             return Response({"error": "device_id is required."}, status=status.HTTP_400_BAD_REQUEST)

#         # Step 3: Define IST timezone
#         ist = pytz.timezone('Asia/Kolkata')

#         # Step 4: Parse UTC datetime strings into naive datetimes
#         utc_start = datetime.strptime(downtime_start, '%Y-%m-%dT%H:%M:%SZ')
#         utc_end = datetime.strptime(downtime_end, '%Y-%m-%dT%H:%M:%SZ')

#         # Step 5: Make timezone-aware in UTC
#         utc_start_aware = utc_start.replace(tzinfo=pytz.UTC)
#         utc_end_aware = utc_end.replace(tzinfo=pytz.UTC)

#         # Step 6: Convert to IST timezone
#         ist_start = utc_start_aware.astimezone(ist)
#         ist_end = utc_end_aware.astimezone(ist)

#         # Step 7: Convert ALL datetimes to naive (required since USE_TZ = False)
#         utc_start_naive = utc_start_aware.replace(tzinfo=None)
#         utc_end_naive = utc_end_aware.replace(tzinfo=None)
#         ist_start_naive = ist_start.replace(tzinfo=None)
#         ist_end_naive = ist_end.replace(tzinfo=None)

#         # Step 8: Save to history table
#         DeviceMaintainenceRecords.objects.create(
#             DeviceID=device_id,
#             dt_start_utc=utc_start_naive,      # naive
#             dt_end_utc=utc_end_naive,          # naive
#             downtime_start=ist_start_naive,    # naive
#             downtime_end=ist_end_naive,        # naive
#             reason=reason,
#             initiated_by=initiated_by,
#         )

#         # Step 9: Save to live table
#         DeviceMaintainenceLive.objects.update_or_create(
#             DeviceID=device_id,
#             defaults={
#                 'dt_start_utc': utc_start_naive,      # naive
#                 'dt_end_utc': utc_end_naive,          # naive
#                 'downtime_start': ist_start_naive,    # naive
#                 'downtime_end': ist_end_naive,        # naive
#                 'reason': reason,
#                 'initiated_by': initiated_by,
#             }
#         )

#         return Response({"message": f'Maintenance update for DeviceID {device_id} saved'}, status=status.HTTP_200_OK)

#     except Exception as e:
#         return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
#new
@api_view(['POST'])
def device_downtime_or_maintainence(request):
    """
    Single POST API to handle device downtime:
    Supports actions: create, update, cancel, complete

    Payload Examples:
    {
        "action": "create",
        "device_id": "DEVICE123",
        "downtime_start": "2025-07-24T10:00:00Z",
        "downtime_end": "2025-07-24T14:00:00Z",
        "reason": "Firmware upgrade",
        "initiated_by": "OEM"
    }

    {
        "action": "update",
        "device_id": "DEVICE123",
        "downtime_start": "2025-07-24T12:00:00Z",
        "downtime_end": "2025-07-24T15:00:00Z",
        "reason": "Updated schedule"
    }

    {
        "action": "cancel",
        "device_id": "DEVICE123",
        "reason": "Cancelled due to weather"
    }

    {
        "action": "complete",
        "device_id": "DEVICE123",
        "reason": "Maintenance completed early"
    }
    """
    try:
        # Step 1: Extract request data
        action = request.data.get("action")  # Required field: create | update | cancel | complete
        device_id = request.data.get("device_id")  # Required device ID
        downtime_start = request.data.get("downtime_start")  # Required only for create/update
        downtime_end = request.data.get("downtime_end")  # Required only for create/update
        reason = request.data.get("reason")  # Required for all actions
        initiated_by = request.data.get("initiated_by")  # Optional unless create

        # Step 2: Validate required fields
        if not action or not device_id or not reason:
            return Response({"error": "action, device_id, and reason are required."}, status=status.HTTP_400_BAD_REQUEST)

        # Step 3: Timezone setup
        ist = pytz.timezone('Asia/Kolkata')

        # Step 4: Handle Create Action
        if action == "create":
            if not downtime_start or not downtime_end or not initiated_by:
                return Response({"error": "downtime_start, downtime_end and initiated_by are required for 'create' action."},
                                status=status.HTTP_400_BAD_REQUEST)

            # Check if there is any existing downtime for this device with status 'scheduled' or 'active'
            existing = DeviceMaintainenceLive.objects.filter(DeviceID=device_id).first()

            if existing:
                # Compare current datetime with the existing downtime_end
                # existing.dt_end_utc is naive datetime in UTC (per your model)
                now_utc = datetime.utcnow()  # current UTC naive datetime

                # If existing downtime's end time is in future (has NOT passed), reject new create request
                if existing.status in ['scheduled'] and existing.dt_end_utc > now_utc:
                    return Response(
                        {"error": "Existing downtime is scheduled and has not ended yet. Please update/cancel/complete before creating new downtime."},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                # else downtime has ended, so allow creating new downtime

            # Proceed with create logic
            # Parse UTC timestamps into datetime objects
            utc_start = datetime.strptime(downtime_start, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=pytz.UTC)
            utc_end = datetime.strptime(downtime_end, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=pytz.UTC)

            # Convert UTC datetimes to IST timezone
            ist_start = utc_start.astimezone(ist)
            ist_end = utc_end.astimezone(ist)

            # Convert to naive datetime (USE_TZ=False in settings)
            utc_start_naive = utc_start.replace(tzinfo=None)
            utc_end_naive = utc_end.replace(tzinfo=None)
            ist_start_naive = ist_start.replace(tzinfo=None)
            ist_end_naive = ist_end.replace(tzinfo=None)

            # Save to historical records table
            DeviceMaintainenceRecords.objects.create(
                DeviceID=device_id,
                dt_start_utc=utc_start_naive,
                dt_end_utc=utc_end_naive,
                downtime_start=ist_start_naive,
                downtime_end=ist_end_naive,
                reason=reason,
                initiated_by=initiated_by
            )

            # Save to live table (create/update)
            DeviceMaintainenceLive.objects.update_or_create(
                DeviceID=device_id,
                defaults={
                    'dt_start_utc': utc_start_naive,
                    'dt_end_utc': utc_end_naive,
                    'downtime_start': ist_start_naive,
                    'downtime_end': ist_end_naive,
                    'reason': reason,
                    'initiated_by': initiated_by,
                    'status': 'scheduled'
                }
            )

            return Response({"message": f'Downtime created for DeviceID {device_id}.'}, status=status.HTTP_201_CREATED)


        # Step 5: Handle Update Action (allowed only if status is 'scheduled')
        elif action == "update":
            try:
                live = DeviceMaintainenceLive.objects.get(DeviceID=device_id)
            except DeviceMaintainenceLive.DoesNotExist:
                return Response({"error": "No live downtime entry found."}, status=status.HTTP_404_NOT_FOUND)

            if live.status != "scheduled":
                return Response({"error": "Only scheduled downtimes can be updated."}, status=status.HTTP_400_BAD_REQUEST)

            # Update timestamps if provided
            if downtime_start:
                utc_start = datetime.strptime(downtime_start, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=pytz.UTC)
                live.dt_start_utc = utc_start.replace(tzinfo=None)
                live.downtime_start = utc_start.astimezone(ist).replace(tzinfo=None)

            if downtime_end:
                utc_end = datetime.strptime(downtime_end, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=pytz.UTC)
                live.dt_end_utc = utc_end.replace(tzinfo=None)
                live.downtime_end = utc_end.astimezone(ist).replace(tzinfo=None)

            live.reason = reason
            live.save()
            return Response({"message": f'Downtime updated for DeviceID {device_id}.'}, status=status.HTTP_200_OK)

        # Step 6: Handle Cancel Action (allowed only if status is 'scheduled')
        elif action == "cancel":
            try:
                live = DeviceMaintainenceLive.objects.get(DeviceID=device_id)
            except DeviceMaintainenceLive.DoesNotExist:
                return Response({"error": "No live downtime entry found."}, status=status.HTTP_404_NOT_FOUND)

            if live.status != "scheduled":
                return Response({"error": "Only scheduled downtimes can be cancelled."}, status=status.HTTP_400_BAD_REQUEST)

            live.delete()
            return Response({"message": f'Downtime cancelled for DeviceID {device_id}.', "cancel_reason": reason}, status=status.HTTP_200_OK)

        # Step 7: Handle Complete Action (allowed only if status is 'scheduled')
        elif action == "complete":
            try:
                live = DeviceMaintainenceLive.objects.get(DeviceID=device_id)
            except DeviceMaintainenceLive.DoesNotExist:
                return Response({"error": "No live downtime entry found."}, status=status.HTTP_404_NOT_FOUND)

            if live.status != "scheduled":
                return Response({"error": "Only scheduled downtimes can be completed."}, status=status.HTTP_400_BAD_REQUEST)

            now_utc = datetime.utcnow()  # Get current UTC time (naive)
            now_ist = pytz.UTC.localize(now_utc).astimezone(ist).replace(tzinfo=None)

            live.dt_end_utc = now_utc
            live.downtime_end = now_ist
            live.reason = reason
            live.status = "completed"
            live.save()
            return Response({"message": f'Downtime completed for DeviceID {device_id}.'}, status=status.HTTP_200_OK)

        # Step 8: Handle invalid action
        else:
            return Response({"error": "Invalid action. Must be one of: create, update, cancel, complete."}, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


#=======================================================================================================


@api_view(['GET'])  # This decorator makes the function a GET API endpoint
def get_future_or_active_downtimes(request):
    """
    API to fetch all future scheduled or currently active downtimes.
    """
    # Get the current UTC time for comparison
    now = timezone.now()

    # Fetch downtimes where:
    # 1. status is "scheduled"
    # 2. downtime_end is still in the future (not expired)
    downtimes = DeviceMaintainenceLive.objects.filter(
        status="scheduled",
        downtime_end__gt=now
    )

    # Prepare response data list
    data = []
    utc = pytz.UTC

    # Iterate through each downtime record
    for d in downtimes:
        # Default status as "scheduled"
        current_status = "scheduled"

        # Check if downtime is currently active (now between start and end)
        if d.downtime_start <= now <= d.downtime_end:
            current_status = "active"   # override status

        # Append dictionary to response list
        data.append({
            "DeviceID": d.DeviceID,
            
            # Make naive datetime aware in UTC, then format as ISO with Z
            "downtime_start": d.dt_start_utc.replace(tzinfo=utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "downtime_end": d.dt_end_utc.replace(tzinfo=utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            
            "reason": d.reason,
            "initiated_by": d.initiated_by,
            "status": current_status  # dynamically set status
        })

    # Return response as JSON
    return Response(data)


#=======================================================================================================

