from django.db import connection
from .models import *
import os
from datetime import datetime
from django.conf import settings
import re
from django.utils import timezone

# Define a function to dynamically create the table if it doesn't exist
def create_table_if_not_exists(table_name):
    with connection.cursor() as cursor:
        # Create a table with dynamic columns if it doesn’t already exist
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
                id SERIAL PRIMARY KEY,
                user_id VARCHAR(255),
                password VARCHAR(255),
                login_datetime TIMESTAMP,
                logout_datetime TIMESTAMP,
                photo_folder_dir VARCHAR(255)
            );
        """)



from datetime import datetime
import os
from django.conf import settings

def filter_device_images(DeviceID):
    # Get all AccessDetails entries with the specific DeviceID
    accessdetails_entries = AccessDetails.objects.filter(DeviceID=DeviceID)
    
    # Define the directory path for the images based on DeviceID
    folder_path = os.path.join(settings.BASE_DIR, 'media', 'uploads', str(DeviceID))
    
    # List all files in the directory
    all_images = os.listdir(folder_path)
    
    # Dictionary to hold filtered images per UserID
    filtered_images_by_user = {}
    
    # Loop through each AccessDetails entry
    for accessdetails_ins in accessdetails_entries:
        # Retrieve UserID, login, and logout datetimes
        user_id = accessdetails_ins.user_id
        login_time = accessdetails_ins.login_datetime
        logout_time = accessdetails_ins.logout_datetime

        # Initialize a list to hold the filtered images for this user
        filtered_images = []

        # Loop through each file and filter by date and time in the filename
        for file_name in all_images:
            try:
                # Extract the timestamp portion from the file name
                timestamp_str = file_name.split('_')[-1].split('.')[0]  # Extract '20241105-191812' part
                file_datetime = datetime.strptime(timestamp_str, "%Y%m%d-%H%M%S")

                # Check if the image's datetime falls between login and logout times
                if login_time <= file_datetime and (logout_time is None or file_datetime <= logout_time):
                    # Check if the filename corresponds to the current user (user_id)
                    file_user_id = file_name.split('_')[1]  # Extract user_id from the filename (e.g., '1002' from '12345_1002_20241105-191812.jpg')

                    if file_user_id == str(user_id):  # Ensure the file belongs to this user
                        # Construct the relative path (excluding MEDIA_URL)
                        image_path = os.path.join('uploads', str(DeviceID), file_name)
                        filtered_images.append(image_path)

            except (IndexError, ValueError):
                # Handle unexpected filename formats that don't match the pattern
                continue

        # If logout_time is None, include both the first and latest images for the user
        if logout_time is None and filtered_images:
            # Get the first image (the earliest one based on the timestamp)
            first_image = min(filtered_images, key=lambda img: datetime.strptime(img.split('_')[-1].split('.')[0], "%Y%m%d-%H%M%S"))
            
            # Get the latest image (the most recent one based on the datetime)
            latest_image = max(filtered_images, key=lambda img: datetime.strptime(img.split('_')[-1].split('.')[0], "%Y%m%d-%H%M%S"))
            
            # Assign both the first and latest images to the user_id
            filtered_images_by_user[user_id] = [first_image, latest_image]

        # Otherwise, if logout_time is not None, include the first and last image for the user
        elif filtered_images:
            # Get the first image (the earliest one based on the timestamp)
            first_image = min(filtered_images, key=lambda img: datetime.strptime(img.split('_')[-1].split('.')[0], "%Y%m%d-%H%M%S"))
            
            # Get the last image (the most recent one before logout_time based on the timestamp)
            last_image = max(filtered_images, key=lambda img: datetime.strptime(img.split('_')[-1].split('.')[0], "%Y%m%d-%H%M%S"))
            
            # Assign both the first and last images to the user_id
            filtered_images_by_user[user_id] = [first_image, last_image]
    
    # print('filtered_images_by_user', filtered_images_by_user)
    # Send the dictionary with images filtered by UserID to the frontend
    return filtered_images_by_user


#=======================================================================================================


def door_master_key(DeviceID):
    # Define the directory path for the device
    image_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads', str(DeviceID))
    
    # Check if the directory exists
    if os.path.exists(image_dir):
        # Compile the pattern to match the filename
        pattern = re.compile(rf"^{DeviceID}__\d{{8}}-\d{{6}}\.jpg$")
        
        # Filter and sort files to get the latest photo
        matching_files = sorted(
            (file_name for file_name in os.listdir(image_dir) if pattern.match(file_name)),
            reverse=True
        )
        
        # Return the last photo (latest in name-based sorting) or None
        return matching_files[0] if matching_files else None

    return None


#=======================================================================================================


#hex to ascii
def hex_to_ascii(hex_string):
    # Initialize an empty string to store the ASCII result
    ascii_string = ""

    # Loop through the hex string, taking 2 characters at a time
    for i in range(0, len(hex_string), 2):
        # Extract a 2-character hex chunk
        hex_chunk = hex_string[i:i+2]

        # Convert the hex chunk to a decimal integer using base 16
        decimal_value = int(hex_chunk, 16)

        # Convert the decimal value to its corresponding ASCII character
        ascii_char = chr(decimal_value)

        # Append the ASCII character to the final result
        ascii_string += ascii_char

    # Return the full ASCII string
    return ascii_string


#=======================================================================================================

#hex_to_decimal
def hex_to_decimal(hex_string):
    # Convert the hex string to decimal using int() with base 16
    decimal_value = int(hex_string, 16)

    # Return the result
    return decimal_value


#=======================================================================================================




import os  # Importing the os module to handle file system paths and operations
import re  # Importing the re module to work with regular expressions
from django.conf import settings  # Importing Django's settings to get BASE_DIR

def get_latest_device_photo_filename(DeviceID):
    """
    Returns the latest photo filename for the given DeviceID.
    Supports filenames like:
      1. DeviceID_XXXX_YYYYMMDD-HHMMSS.jpg
      2. DeviceID__YYYYMMDD-HHMMSS.jpg
    """

    # Construct the absolute directory path where the photos are stored
    image_dir = os.path.join(settings.BASE_DIR, 'media', 'uploads', str(DeviceID))

    # If the directory doesn't exist, return None
    if not os.path.exists(image_dir):
        return None

    # Compile two regex patterns to match both filename types
    # Pattern 1: DeviceID_XXXX_YYYYMMDD-HHMMSS.jpg
    # pattern1 = re.compile(rf"^{DeviceID}_\d{{4}}_(\d{{8}}-\d{{6}})\.jpg$")
    pattern1 = re.compile(rf"^{DeviceID}_\d{{1,4}}_(\d{{8}}-\d{{6}})\.jpg$")

    # Pattern 2: DeviceID__YYYYMMDD-HHMMSS.jpg (with double underscore)
    pattern2 = re.compile(rf"^{DeviceID}__(\d{{8}}-\d{{6}})\.jpg$")

    # Initialize variables to track the latest file and time
    latest_file = None
    latest_time = None

    # Loop through all files in the directory
    for filename in os.listdir(image_dir):
        
        match = pattern1.match(filename) or pattern2.match(filename)  # Try both patterns

        if match:
            timestamp_str = match.group(1)  # Extract timestamp part from the match
            try:
                # Convert the timestamp string to a datetime object
                file_time = datetime.strptime(timestamp_str, "%Y%m%d-%H%M%S")

                # If this file is newer than the current latest, update the tracking variables
                if latest_time is None or file_time > latest_time:
                    latest_time = file_time
                    latest_file = filename

            except ValueError:
                # Skip any files with incorrect date formatting
                continue

    # Return the latest file found, or None if no matching file was found
    return latest_file


#=======================================================================================================


def hex_to_int_for_alarms(hex_number):
    decimal_number = int(hex_number, 16)
    return decimal_number

def hex_to_binary_for_alarms(hex_number):
    decimal_number = int(hex_number, 16)
    binary_number = bin(decimal_number)
    binary_number_clean = binary_number[2:]
    binary_number_16bit = binary_number_clean.zfill(16)
    return binary_number_16bit

#=======================================================================================================


def parse_datetime(dt_str):
    # Try both formats one by one
    for fmt in ('%d%m%y %H%M%S', '%Y-%m-%d %H:%M:%S'):
        try:
            # Try parsing using the current format
            return datetime.strptime(dt_str.strip(), fmt)
        except ValueError:
            # If parsing fails, continue to try next format
            continue
    # If no format matched, raise an error
    raise ValueError(f"Unknown datetime format: {dt_str}")

#=======================================================================================================





from datetime import datetime, timedelta



def is_time_difference_more_than_10_minutes(passed_time_str):
    """
    This function compares the passed datetime string with the current time.
    If the difference is more than 10 minutes, it returns 1; otherwise, it returns 0.

    :param passed_time_str: A string in format 'YYYYMMDD-HHMMSS' (e.g., '20250613-155304')
    :return: 1 if difference > 10 minutes, else 0
    """
    # Define the format of the input string so it can be parsed
    datetime_format = "%Y%m%d-%H%M%S"  # This format matches '20250613-155304'

    # Convert the passed string to a datetime object using strptime
    passed_time = datetime.strptime(passed_time_str, datetime_format)

    # Get the current time as a datetime object
    current_time = datetime.now()

    # Calculate the absolute difference between the current time and passed time
    time_difference = abs(current_time - passed_time)

    # Compare the difference with 10 minutes using timedelta
    if time_difference > timedelta(minutes=10):
        return 1  # Return 1 if difference is more than 10 minutes
    else:
        return 0  # Return 0 if difference is 10 minutes or less
    

#=======================================================================================================


# def store_active_alarms(device_id, alarm_data, received_datetime):
#     """
#     Process and store active alarms in ActiveAlarm model
#     Args:
#         device_id: Device identifier
#         alarm_data: Dictionary containing alarm data from LiveData
#         received_datetime: Timestamp when data was received
#     """
#     try:
#         # First collect all currently active alarms
#         current_alarms = set()
        
#         # Process basic alarms
#         if alarm_data.get('smoke_sensor') == '1':
#             current_alarms.add(('SMOKE_DETECTED', 'smoke_sensor'))
            
#         if alarm_data.get('leakage_sensor') == '1':
#             current_alarms.add(('FLOOD_DETECTED', 'leakage_sensor'))
            
#         if alarm_data.get('Water_Leak_voltage_status') == '1':
#             current_alarms.add(('WATER_LEAK', 'water_leak'))

#         # Process temperature alarms
#         try:
#             temp = float(alarm_data.get('rack_temperature_sensor', 0))
#             if not (0 <= temp <= 99):
#                 current_alarms.add(('TEMP_FAIL', 'rack_temp'))
#             if temp > 60:
#                 current_alarms.add(('HIGH_TEMP', "rack_temp"))
#         except ValueError:
#             pass

#         # Process fan status alarms
#         try:
#             fan_feedback = alarm_data.get('fan_feedback', '')
#             fan_relay_status = alarm_data.get('fan_relay_status', '000')[0:3]  # Default to '000' if None
#             fan_feedback_list = list(fan_feedback)
#             fan_relay_list = list(fan_relay_status)
#             relay_mapping = [0, 0, 0, 1, 1, 2]  # Mapping of fans to relays

#             for i in range(len(fan_feedback_list)):
#                 feedback = fan_feedback_list[i]
#                 expected = fan_relay_list[relay_mapping[i]]
                
#                 if feedback != expected:
#                     current_alarms.add((f'FAN_FAIL_{i+1}', f'fan_{i+1}'))
#         except Exception as e:
#             print(f"Error processing fan status for device {device_id}: {e}")

#         # Process complex alarms if Alaram_status exists
#         alarm_str = alarm_data.get('Alaram_status')
#         if alarm_str:
#             # Process all alarm types (using the same alarm maps you defined)
#             current_alarms.update(process_alarm_status(alarm_str, device_id))

#         # Now update the active alarms
#         update_active_alarms(device_id, current_alarms, received_datetime)

#     except Exception as e:
#         print(f"Error storing active alarms for device {device_id}: {e}")


# def process_alarm_status(alarm_str, device_id):
#     """
#     Process the alarm status string and return set of active alarms
#     Returns set of tuples: {(alarm_type, alarm_code), ...}
#     """
#     active_alarms = set()
    
#     # Extract alarm substrings
#     sys_ala_reg1 = alarm_str[6:10]
#     sys_ala_reg2 = alarm_str[10:14]
#     rec1 = alarm_str[14:18]
#     rec2 = alarm_str[18:22]
#     solar = alarm_str[22:26]
#     li_Ion_warning = alarm_str[26:30]
#     li_Ion_protection = alarm_str[30:34]
#     inv_ala1 = alarm_str[34:38]
#     inv_ala2 = alarm_str[38:42]

#     # Define alarm maps
#     sys_alarm1_map = {
#         0x0001: ("Mains Fail", 'MAJOR'),
#         0x0002: ("Site On Battery", 'Minor'),
#         0x0004: ("Site Battery Low", 'CRITICAL'),
#         0x0008: ("Battery LVD", 'MAJOR'),
#         0x0010: ("Single Rectifier Fail", 'MINOR'),
#         0x0020: ("Multiple Rectifier Fail", 'MAJOR'),
#         0x0040: ("System Over Load", 'CRITICAL'),
#         0x0080: ("Mains on Battery Discharge", 'CRITICAL'),
#         0x0100: ("Battery Cabinet High temperature", 'MAJOR'),
#         0x0200: ("Battery Cabinet High temperature Sensor Fail", 'MINOR'),
#         0x0400: ("DC Voltage High", 'MAJOR'),
#         0x0800: ("Battery Fuse Fail", 'MAJOR'),
#         0x1000: ("Load Fuse/Load MCB fail/trip", 'MINOR'),
#         0x2000: ("SPD Fail", 'MAJOR'),
#         0x4000: ("Cabinet Fire/Smoke", 'CRITICAL'),
#     }

#     sys_alarm2_map = {
#         0x0001: ("Cabinet High temperature", 'MAJOR'),
#         0x0002: ("Cabinet Fan Fail", 'MINOR'),
#         0x0004: ("Cabinet Door Open", 'MINOR'),
#         0x0008: ("Single Solar MPPT Fail", 'MINOR'),
#         0x0010: ("Multiple Solar MPPT Fail", 'MAJOR'),
#         0x0020: ("AC Under Voltage", 'MAJOR'),
#         0x0040: ("AC Over Voltage", 'MAJOR'),
#     }

#     rectifier_map = {
#         0x0001: ("AC Abnormal", 'MAJOR'),
#         0x0002: ("UnderVoltage", 'MAJOR'),
#         0x0004: ("OverVoltage", 'MAJOR'),
#         0x0008: ("Current Limit", 'MAJOR'),
#         0x0010: ("FanFail", 'MINOR'),
#         0x0020: ("PFC Fail", 'MAJOR'),
#         0x0040: ("DCOK", 'MINOR'),
#         0x0080: ("Rectifier Fail", 'MAJOR'),
#         0x0100: ("Rectifier Disable", 'MINOR'),
#     }

#     solar_map = {
#         0x0001: ("Input Abnormal", 'MAJOR'),
#         0x0002: ("Under Voltage", 'MAJOR'),
#         0x0004: ("Over Voltage", 'MAJOR'),
#         0x0008: ("Current Limit", 'MAJOR'),
#         0x0010: ("Fan Fail", 'MINOR'),
#         0x0020: ("PFC Fail", 'MAJOR'),
#         0x0040: ("DCOK", 'MINOR'),
#         0x0080: ("Fail", 'MAJOR'),
#         0x0100: ("Disable", 'MINOR'),
#     }

#     liion_warning_map = {
#         0x0001: ("Batt. Over Voltage Warning", 'MAJOR'),
#         0x0002: ("Cell Over Voltage Warning", 'MAJOR'),
#         0x0004: ("Low Voltage Warning", 'MAJOR'),
#         0x0008: ("Low Cell Voltage Warning", 'MAJOR'),
#         0x0010: ("Charge Over Current Warning", 'MAJOR'),
#         0x0020: ("Discharge Over Current Warning", 'MINOR'),
#         0x0080: ("MOSFET over Temp. Warning", 'MINOR'),
#         0x0100: ("Charge Over temperature Warning", 'MINOR'),
#         0x0200: ("Discharge over temperature Warning", 'MINOR'),
#         0x0400: ("Charge low temperature Warning", 'MINOR'),
#         0x0800: ("Discharge low temperature Warning", 'MINOR'),
#         0x1000: ("Low Capacity Warning", 'MINOR'),
#         0x2000: ("Low SOH Warning", 'MINOR'),
#         0x4000: ("Module Isolated ALarm", 'MAJOR'),
#     }

#     liion_protection_map = {
#         0x0001: ("Over Voltage protection", 'CRITICAL'),
#         0x0002: ("Over Cell Voltage protection", 'CRITICAL'),
#         0x0004: ("Low Voltage protection", 'CRITICAL'),
#         0x0008: ("Cell Low Voltage protection", 'CRITICAL'),
#         0x0010: ("Charge over current protection", 'CRITICAL'),
#         0x0020: ("Discharge over current protection", 'CRITICAL'),
#         0x0080: ("MOSFET over temp protection", 'CRITICAL'),
#         0x0100: ("Charge over Temp. protection", 'CRITICAL'),
#         0x0200: ("Discharge over temperature protection", 'CRITICAL'),
#         0x0400: ("Charge Low Temperature protection", 'CRITICAL'),
#         0x0800: ("Discharge Low Temperature protection", 'CRITICAL'),
#         0x1000: ("Low Capacity protection", 'MAJOR'),
#         0x2000: ("Short Circuit protection", 'CRITICAL'),
#     }

#     inverter_map1 = {
#         0x0001: ("DC Link under voltage protection", 'CRITICAL'),
#         0x0002: ("DC Link over voltage protection", 'CRITICAL'),
#         0x0004: ("Battery over current", 'MAJOR'),
#         0x0008: ("Output short", 'CRITICAL'),
#         0x0010: ("Output Overload", 'MAJOR'),
#         0x0020: ("Fault shutdown", 'CRITICAL'),
#         0x0040: ("Inverter Over temperature", 'MAJOR'),
#         0x0080: ("Ambient Over temperature", 'MINOR'),
#         0x0100: ("pushpull Over temperature", 'MAJOR'),
#         0x0200: ("Output State fault", 'MAJOR'),
#         0x0400: ("Unit state fault", 'CRITICAL'),
#         0x0800: ("AC output not ok", 'MAJOR'),
#         0x1000: ("Fan Fault", 'MINOR'),
#         0x2000: ("DC input High", 'MAJOR'),
#         0x4000: ("DC input Low", 'MAJOR'),
#         0x8000: ("AC input Voltage High", 'MAJOR'),
#     }

#     inverter_map2 = {
#         0x0001: ("AC Input Voltage Low", 'MAJOR'),
#         0x0002: ("AC input frequency High", 'MAJOR'),
#         0x0004: ("AC input frequency Low", 'MAJOR'),
#         0x0008: ("DC Abnormal", 'MAJOR'),
#         0x0010: ("AC Abnormal", 'MAJOR'),
#         0x0020: ("Common fault", 'CRITICAL'),
#         0x1000: ("Fan Fault", 'MINOR'),
#     }

#     # Process all alarm types (using your existing alarm maps)
#     active_alarms.update(process_alarm_register(sys_ala_reg1, sys_alarm1_map, 'SYSTEM'))
#     active_alarms.update(process_alarm_register(sys_ala_reg2, sys_alarm2_map, 'SYSTEM'))
#     if rec1 != '0000':
#         active_alarms.update(process_alarm_register(rec1, rectifier_map, 'RECTIFIER_1'))
#     if rec2 != '0000':
#         active_alarms.update(process_alarm_register(rec2, rectifier_map, 'RECTIFIER_2'))
#     active_alarms.update(process_alarm_register(solar, solar_map, 'SOLAR'))
#     active_alarms.update(process_alarm_register(li_Ion_warning, liion_warning_map, 'LIION_WARNING'))
#     active_alarms.update(process_alarm_register(li_Ion_protection, liion_protection_map, 'LIION_PROTECTION'))
#     active_alarms.update(process_alarm_register(inv_ala1, inverter_map1, 'INVERTER'))
#     active_alarms.update(process_alarm_register(inv_ala2, inverter_map2, 'INVERTER'))
    
#     return active_alarms

# def process_alarm_register(hex_str, alarm_map, alarm_type):
#     """
#     Process a single alarm register and return active alarms
#     Returns set of tuples: {(alarm_type, alarm_code), ...}
#     """
#     active_alarms = set()
#     try:
#         reg_int = hex_to_int_for_alarms(hex_str)
#         for bitmask, (alarm_name, severity) in alarm_map.items():
#             if reg_int & bitmask:
#                 alarm_code = f"{alarm_type}_{hex(bitmask)[2:].upper()}"
#                 active_alarms.add((alarm_type, alarm_code))
#     except Exception as e:
#         print(f"Error processing {alarm_type} alarms: {e}")
#     return active_alarms


# # def update_active_alarms(device_id, current_alarms, received_datetime):
# #     """
# #     Update active alarms - delete those that are no longer active
# #     Also removes corresponding acknowledgments for deleted alarms
# #     Args:
# #         device_id: Device identifier
# #         current_alarms: Set of currently active alarms {(alarm_type, alarm_code)}
# #         received_datetime: Timestamp when data was received
# #     """
# #     # Get all existing active alarms for this device
# #     existing_alarms = ActiveAlarm.objects.filter(device_id=device_id)
    
# #     # Convert to set for easy comparison
# #     existing_alarm_set = {(a.alarm_type, a.alarm_code) for a in existing_alarms}
    
# #     # Alarms to delete (exist in DB but not in current alarms)
# #     alarms_to_delete = existing_alarm_set - current_alarms
    
# #     if alarms_to_delete:
# #         # Get the UUIDs of alarms to be deleted
# #         alarms_to_delete_queryset = ActiveAlarm.objects.filter(
# #             device_id=device_id,
# #             alarm_type__in=[a[0] for a in alarms_to_delete],
# #             alarm_code__in=[a[1] for a in alarms_to_delete]
# #         )
        
# #         # Get the UUIDs before deletion
# #         alarm_ids_to_delete = [str(alarm.uuid_key) for alarm in alarms_to_delete_queryset]
        
# #         # Delete from ActiveAlarm
# #         alarms_to_delete_queryset.delete()
        
# #         # Delete corresponding acknowledgments
# #         AcknowledgedAlarm.objects.filter(alarm_id__in=alarm_ids_to_delete).delete()
    
# #     # Alarms to add (exist in current alarms but not in DB)
# #     alarms_to_add = current_alarms - existing_alarm_set
# #     for alarm_type, alarm_code in alarms_to_add:
# #         ActiveAlarm.objects.create(
# #             device_id=device_id,
# #             alarm_type=alarm_type,
# #             alarm_code=alarm_code,
# #             triggered_at=received_datetime
# #         )


# def update_active_alarms(device_id, current_alarms, received_datetime):
#     """
#     Update active alarms - delete those that are no longer active
#     Also removes corresponding acknowledgments for deleted alarms
#     Args:
#         device_id: Device identifier
#         current_alarms: Set of currently active alarms {(alarm_type, alarm_code)}
#         received_datetime: Timestamp when data was received
#     """
#     # Get all existing active alarms for this device
#     existing_alarms = ActiveAlarm.objects.filter(device_id=device_id, resolved=False)
    
#     # Convert to set for easy comparison
#     existing_alarm_set = {(a.alarm_type, a.alarm_code) for a in existing_alarms}
    
#     # Alarms to delete (exist in DB but not in current alarms)
#     alarms_to_delete = existing_alarm_set - current_alarms
    
#     if alarms_to_delete:
#         # Get the UUIDs of alarms to be deleted
#         alarms_to_delete_queryset = ActiveAlarm.objects.filter(
#             device_id=device_id,
#             alarm_type__in=[a[0] for a in alarms_to_delete],
#             alarm_code__in=[a[1] for a in alarms_to_delete]
#         )
        
#         # Get the UUIDs before deletion
#         # alarm_ids_to_delete = [str(alarm.uuid_key) for alarm in alarms_to_delete_queryset]
        
#         # # Delete from ActiveAlarm
#         # alarms_to_delete_queryset.delete()

#         #True if alarm resolved
#         alarms_to_delete_queryset.update(resolved=True, resolved_at=timezone.now())
        
#         # Delete corresponding acknowledgments
#         # AcknowledgedAlarm.objects.filter(alarm_id__in=alarm_ids_to_delete).delete()
    
#     # Alarms to add (exist in current alarms but not in DB)
#     alarms_to_add = current_alarms - existing_alarm_set
#     for alarm_type, alarm_code in alarms_to_add:
#         ActiveAlarm.objects.create(
#             device_id=device_id,
#             alarm_type=alarm_type,
#             alarm_code=alarm_code,
#             triggered_at=received_datetime
#         )


import logging

def store_active_alarms(device_id, alarm_data, received_datetime):
    if device_id == '1055':
        logging.error(f'device_id -{device_id}, cominginside store_active_alarms funtion')
    """
    Process and store active alarms in ActiveAlarm model
    Args:
        device_id: Device identifier
        alarm_data: Dictionary containing alarm data from LiveData
        received_datetime: Timestamp when data was received
    """
    try:
        # First collect all currently active alarms
        current_alarms = set()
        
        # Process basic alarms
        if alarm_data.get('smoke_sensor') == '1':
            current_alarms.add(('SMOKE_DETECTED', 'smoke_sensor'))
            
        if alarm_data.get('leakage_sensor') == '1':
            current_alarms.add(('FLOOD_DETECTED', 'leakage_sensor'))
            
        if alarm_data.get('Water_Leak_voltage_status') == '1':
            current_alarms.add(('WATER_LEAK', 'water_leak'))

        # Process temperature alarms
        try:
            temp = float(alarm_data.get('rack_temperature_sensor', 0))
            if not (0 < temp <= 99):
                current_alarms.add(('TEMP_FAIL', 'rack_temp'))
            if temp > 60:
                current_alarms.add(('HIGH_TEMP', "rack_temp"))
        except ValueError:
            pass

        # Process fan status alarms
        try:
            fan_feedback = alarm_data.get('fan_feedback', '')
            fan_relay_status = alarm_data.get('fan_relay_status', '000')[0:3]  # Default to '000' if None
            fan_feedback_list = list(fan_feedback)
            fan_relay_list = list(fan_relay_status)
            relay_mapping = [0, 0, 0, 1, 1, 2]  # Mapping of fans to relays

            for i in range(len(fan_feedback_list)):
                feedback = fan_feedback_list[i]
                expected = fan_relay_list[relay_mapping[i]]
                
                if feedback != expected:
                    current_alarms.add((f'FAN_FAIL_{i+1}', f'fan_{i+1}'))
        except Exception as e:
            print(f"Error processing fan status for device {device_id}: {e}")

        # Process complex alarms if Alaram_status exists
        alarm_str = alarm_data.get('Alaram_status')
        if alarm_str:
            # Process all alarm types (using the same alarm maps you defined)
            current_alarms.update(process_alarm_status(alarm_str, device_id))

        # Now update the active alarms
        update_active_alarms(device_id, current_alarms, received_datetime)

    except Exception as e:
        print(f"Error storing active alarms for device {device_id}: {e}")


def process_alarm_status(alarm_str, device_id):
    """
    Process the alarm status string and return set of active alarms
    Returns set of tuples: {(alarm_type, alarm_code), ...}
    """
    active_alarms = set()
    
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

    # Define alarm maps
    sys_alarm1_map = {
        0x0001: ("Mains Fail", 'MAJOR'),
        0x0002: ("Site On Battery", 'Minor'),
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

    # Process all alarm types (using your existing alarm maps)
    active_alarms.update(process_alarm_register(sys_ala_reg1, sys_alarm1_map, 'SYSTEM'))
    active_alarms.update(process_alarm_register(sys_ala_reg2, sys_alarm2_map, 'SYSTEM'))
    if rec1 != '0000':
        active_alarms.update(process_alarm_register(rec1, rectifier_map, 'RECTIFIER_1'))
    if rec2 != '0000':
        active_alarms.update(process_alarm_register(rec2, rectifier_map, 'RECTIFIER_2'))
    active_alarms.update(process_alarm_register(solar, solar_map, 'SOLAR'))
    active_alarms.update(process_alarm_register(li_Ion_warning, liion_warning_map, 'LIION_WARNING'))
    active_alarms.update(process_alarm_register(li_Ion_protection, liion_protection_map, 'LIION_PROTECTION'))
    active_alarms.update(process_alarm_register(inv_ala1, inverter_map1, 'INVERTER'))
    active_alarms.update(process_alarm_register(inv_ala2, inverter_map2, 'INVERTER'))
    
    return active_alarms

def process_alarm_register(hex_str, alarm_map, alarm_type):
    """
    Process a single alarm register and return active alarms
    Returns set of tuples: {(alarm_type, alarm_code), ...}
    """
    active_alarms = set()
    try:
        reg_int = hex_to_int_for_alarms(hex_str)
        for bitmask, (alarm_name, severity) in alarm_map.items():
            if reg_int & bitmask:
                alarm_code = f"{alarm_type}_{hex(bitmask)[2:].upper()}"
                active_alarms.add((alarm_type, alarm_code))
    except Exception as e:
        print(f"Error processing {alarm_type} alarms: {e}")
    return active_alarms



def update_active_alarms(device_id, current_alarms, received_datetime):
    """
    Update active alarms - delete those that are no longer active
    Also removes corresponding acknowledgments for deleted alarms
    Args:
        device_id: Device identifier
        current_alarms: Set of currently active alarms {(alarm_type, alarm_code)}
        received_datetime: Timestamp when data was received
    """
    # Get all existing active alarms for this device
    existing_alarms = ActiveAlarm.objects.filter(device_id=device_id, resolved=False)
    
    # Convert to set for easy comparison
    existing_alarm_set = {(a.alarm_type, a.alarm_code) for a in existing_alarms}
    
    # Alarms to delete (exist in DB but not in current alarms)
    alarms_to_delete = existing_alarm_set - current_alarms
    
    if device_id == '1055':
        logging.error(f'ACTIVE ALARM DELETE Funtion - {device_id},{alarms_to_delete}')

    if alarms_to_delete:
        # Get the UUIDs of alarms to be deleted
        alarms_to_delete_queryset = ActiveAlarm.objects.filter(
            device_id=device_id,
            alarm_type__in=[a[0] for a in alarms_to_delete],
            alarm_code__in=[a[1] for a in alarms_to_delete]
        )
        
        # Get the UUIDs before deletion
        # alarm_ids_to_delete = [str(alarm.uuid_key) for alarm in alarms_to_delete_queryset]
        
        # # Delete from ActiveAlarm
        # alarms_to_delete_queryset.delete()
        if device_id == '1055':
            logging.error(f'ACTIVE ALARM DELETE - {device_id},{alarms_to_delete_queryset}')
        #True if alarm resolved
        try:
            qq = alarms_to_delete_queryset.update(resolved=True, resolved_at=timezone.now())
        except Exception as e:
            logging.exception(f"Error while updating alarms for device {device_id}: {e}")
        if device_id == '1055':
            logging.error(f'qqasdasdasdasdasdsd - {device_id},{qq}')
        
        # Delete corresponding acknowledgments
        # AcknowledgedAlarm.objects.filter(alarm_id__in=alarm_ids_to_delete).delete()
    
    # Alarms to add (exist in current alarms but not in DB)
    alarms_to_add = current_alarms - existing_alarm_set
    for alarm_type, alarm_code in alarms_to_add:
        ActiveAlarm.objects.create(
            device_id=device_id,
            alarm_type=alarm_type,
            alarm_code=alarm_code,
            triggered_at=received_datetime
        )

#=======================================================================================================


def check_poweroff_accessed_userpwd_exception(request):
    try:
        # Step 1: Decode the body into a string (ignore invalid bytes to avoid errors)
        body_unicode = request.body.decode('utf-8', errors='ignore')

        # Step 2: Check if the body contains a backslash (`\`)
        if '\\' in body_unicode:
            return True  # Condition 1 met: backslash exists anywhere in the body

        # Step 3: Use regex to extract the value of "poweroff_accessed_userpwd"
        match = re.search(r'"poweroff_accessed_userpwd"\s*:\s*"([^"]*)"', body_unicode)
        if match:
            pwd_value = match.group(1)  # Extract the string value
            if len(pwd_value) > 200:    # Condition 2: Check length
                return True  # Condition 2 met: value is too long

    except Exception:
        pass  # On any error, just continue (don't crash)

    return False  # If neither condition is met, return False


#=======================================================================================================


def is_device_under_maintenance(device_id):
    """
    This function checks if the device with given device_id
    is currently under maintenance based on the downtime window.
    """
    
    # Get current datetime
    now = datetime.now()

    # Query the DeviceMaintainenceLive model for records matching the given DeviceID
    # and where current time is between downtime_start and downtime_end
    maintenance_exists = DeviceMaintainenceLive.objects.filter(
        DeviceID=device_id,                # Filter by specific device ID
        downtime_start__lte=now,          # downtime_start should be less than or equal to current time
        downtime_end__gte=now             # downtime_end should be greater than or equal to current time
    ).exists()                            # Check if such a record exists

    # Return True if such maintenance record exists, else False
    return maintenance_exists


#=======================================================================================================
