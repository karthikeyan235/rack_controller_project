from django.shortcuts import render,redirect
from rack_controller_app1.models import FirmwareUpgrade,FirmwareUpgradeLogs
from .forms import BinFileForm,HUPSBinFileForm
import os
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone


import os  # Used for path operations
from django.http import FileResponse, Http404,JsonResponse  # For returning files and handling 404
from django.conf import settings  # To get base directory from settings
from django.views.decorators.http import require_GET  # Restrict to GET requests only

# Create your views here.

#=======================================================================================================


# @login_required(login_url='login')
# def processor_bin_file_upload(request):
#     if request.method == 'POST':  # Check if the request is a POST (form submitted)
#         form = BinFileForm(request.POST, request.FILES)  # Bind form with POST data and uploaded files
#         if form.is_valid():  # Check if the form is valid (i.e., passes all validation)
#             uploaded_file = request.FILES['file']  # Extract the uploaded file from the request

#             # Define the directory path where the firmware file will be saved
#             pro_directory = os.path.join(settings.BASE_DIR, 'firmware_uploads' , 'FW_processor')

#             # Check if the directory does not exist, and create it if needed
#             if not os.path.exists(pro_directory):  # If the 'firmware_uploads' folder does not exist
#                 os.makedirs(pro_directory)  # Create the directory

#             # Define the full path for saving the uploaded file (always saved as 'Upload_file.bin')
#             pro_file_path = os.path.join(pro_directory, 'output')


#             # Get the expected size of the uploaded file
#             expected_size = uploaded_file.size  # Size in bytes

#             # Initialize actual bytes written
#             written_size = 0
            
#             # Save the uploaded file to the server in chunks (to handle large files efficiently)
#             with open(pro_file_path, 'wb+') as destination:  # Open the destination file in binary write mode
#                 for chunk in uploaded_file.chunks():  # Iterate through file chunks
#                     destination.write(chunk)  # Write each chunk to the file
#                     written_size += len(chunk)  # Accumulate bytes written

#             # Compare written size with expected size
#             if written_size == expected_size:

#                 FirmwareUpgrade.objects.update(fw_processor_bit=True,fw_upgrade_processor=timezone.now())

#                 print("✅ File uploaded successfully! Expected:", expected_size, "bytes, Written:", written_size, "bytes")
#                 messages.success(request,"✅ File uploaded successfully.")
#             else:
#                 print("❌ Upload incomplete! Expected:", expected_size, "bytes, Written:", written_size, "bytes")
#                 messages.error(request,"❌ File Upload Failed!!")
#             # Render the same page again with a success/failure message and the form
#             return redirect('processor_bin_file_upload')
#     else:
#         # If GET request, instantiate an empty form (to display upload page)
#         form = BinFileForm()

#     # Render the template with the empty or bound form
#     return render(request, 'fw_PROCESSOR_upgrade.html', {'form': form})


#=======================================================================================================


# @login_required(login_url='login')
# def controller_bin_file_upload(request):
#     if request.method == 'POST':  # Check if the request is a POST (form submitted)
#         form = BinFileForm(request.POST, request.FILES)  # Bind form with POST data and uploaded files
#         if form.is_valid():  # Check if the form is valid (i.e., passes all validation)
#             uploaded_file = request.FILES['file']  # Extract the uploaded file from the request

#             # Define the directory path where the firmware file will be saved
#             directory = os.path.join(settings.BASE_DIR, 'firmware_uploads' , 'FW_controller')

#             # Check if the directory does not exist, and create it if needed
#             if not os.path.exists(directory):  # If the 'firmware_uploads' folder does not exist
#                 os.makedirs(directory)  # Create the directory

#             # Define the full path for saving the uploaded file (always saved as 'Upload_file.bin')
#             file_path = os.path.join(directory, 'exicom_boot.bin')

#             print('file_path', file_path)  # Debug print to show where the file will be saved

#             # Get the expected size of the uploaded file
#             expected_size = uploaded_file.size  # Size in bytes

#             # Initialize actual bytes written
#             written_size = 0
            
#             # Save the uploaded file to the server in chunks (to handle large files efficiently)
#             with open(file_path, 'wb+') as destination:  # Open the destination file in binary write mode
#                 for chunk in uploaded_file.chunks():  # Iterate through file chunks
#                     destination.write(chunk)  # Write each chunk to the file
#                     written_size += len(chunk)  # Accumulate bytes written

#             # Compare written size with expected size
#             if written_size == expected_size:

#                 FirmwareUpgrade.objects.update(fw_controller_bit=True,fw_upgrade_controller=timezone.now())

#                 messages.success(request,"✅ File uploaded successfully.")
#             else:
#                 print("❌ Upload incomplete! Expected:", expected_size, "bytes, Written:", written_size, "bytes")
#                 messages.error(request,"❌ File Upload Failed!!")
#             # Render the same page again with a success/failure message and the form
#             return redirect('controller_bin_file_upload')
#     else:
#         # If GET request, instantiate an empty form (to display upload page)
#         form = BinFileForm()

#     # Render the template with the empty or bound form
#     return render(request, 'fw_CONTROLLER_upgrade.html', {'form': form})


#=======================================================================================================


@login_required(login_url='login')
def dual_bin_file_upload(request):
    form = BinFileForm()

    if request.method == 'POST':
        form = BinFileForm(request.POST, request.FILES)
        if form.is_valid():
            device_ids = form.cleaned_data['device_ids']  # List of selected DeviceIDs
            processor_file = request.FILES.get('processor_file')
            controller_file = request.FILES.get('controller_file')
            file_upload_time = timezone.now()

            # Handle Processor File Upload
            if processor_file:
                if processor_file.name != 'output':
                    messages.warning(request, "⚠️Processor filename should be 'output'")
                    return redirect('dual_bin_file_upload')
                


                directory = os.path.join(settings.BASE_DIR, 'firmware_uploads', 'FW_processor')
                os.makedirs(directory, exist_ok=True)
                file_path = os.path.join(directory, 'output')
                expected_size = processor_file.size
                written_size = 0
                with open(file_path, 'wb+') as dest:
                    for chunk in processor_file.chunks():
                        dest.write(chunk)
                        written_size += len(chunk)

                if written_size == expected_size:

                    fw_ins_pro = FirmwareUpgrade.objects.filter(DeviceID__in=device_ids)
                
                    fw_true_pro = fw_ins_pro.filter(fw_processor_bit = True).values_list('DeviceID', flat = True)

                    if fw_true_pro:
                        # messages.warning(request, f"⚠️Processor file already uploaded for deviceID - {list(fw_true_pro)} , please wait till it completes ")
                        messages.warning(request, f"⚠️ DeviceID(s) {list(fw_true_pro)} already has a pending processor upgrade. Please wait for confirmation before uploading again.")

                    fw_false_pro = fw_ins_pro.filter(fw_processor_bit = False)

                    fw_false_pro_list = list(fw_false_pro.values_list('DeviceID', flat = True))
                    
                    

                    fw_false_pro.update(fw_processor_bit=True, fw_upgrade_processor=file_upload_time)
                    if fw_false_pro_list:
                        oobj_lst = [FirmwareUpgradeLogs(DeviceID = deviceid,file_type = 'Processor',file_name = processor_file.name,upload_time = file_upload_time,) for deviceid in fw_false_pro_list]
                        FirmwareUpgradeLogs.objects.bulk_create(oobj_lst)
                        messages.success(request, f"✅ Processor file uploaded to server successfully for DeviceID - {fw_false_pro_list}.")
                else:
                    messages.error(request, "❌ Processor file upload failed!")


            # Handle Controller File Upload
            if controller_file:
                if controller_file.name != 'exicom_boot.bin':
                    messages.warning(request, "⚠️Controller filename should be 'exicom_boot.bin'")
                    return redirect('dual_bin_file_upload')

                directory = os.path.join(settings.BASE_DIR, 'firmware_uploads', 'FW_controller')
                os.makedirs(directory, exist_ok=True)
                file_path = os.path.join(directory, 'exicom_boot.bin')
                expected_size = controller_file.size
                written_size = 0
                with open(file_path, 'wb+') as dest:
                    for chunk in controller_file.chunks():
                        dest.write(chunk)
                        written_size += len(chunk)


                if written_size == expected_size:

                    fw_ins_cont = FirmwareUpgrade.objects.filter(DeviceID__in=device_ids)
                
                    fw_true_cont = fw_ins_cont.filter(fw_controller_bit = True).values_list('DeviceID', flat = True)
                    if fw_true_cont:
                        messages.warning(request, f"⚠️ DeviceID(s) {list(fw_true_cont)} already has a pending Controller upgrade. Please wait for confirmation before uploading again.")

                    fw_false_cont = fw_ins_cont.filter(fw_controller_bit = False)

                    fw_false_cont_list = list(fw_false_cont.values_list('DeviceID', flat = True))

                    fw_false_cont.update(fw_controller_bit=True, fw_upgrade_controller=file_upload_time)


                    if fw_false_cont_list:
                        obj_lst = [FirmwareUpgradeLogs(DeviceID = deviceid,file_type = 'Controller',file_name = controller_file.name,upload_time = file_upload_time,) for deviceid in fw_false_cont_list]
                        FirmwareUpgradeLogs.objects.bulk_create(obj_lst)

                        messages.success(request, f"✅ Controller file uploaded to server successfully for DeviceID - {fw_false_cont_list}.")
                else:
                    messages.error(request, "❌ Controller file upload failed!")

            if not processor_file and not controller_file:
                messages.warning(request, "⚠️ Please select at least one file to upload.")

            # ✅ At this point, you have access to the selected device_ids list
            print("Selected Device IDs:", device_ids)  # You can act on each device ID if needed

            return redirect('dual_bin_file_upload')
        else:
            messages.error(request, "❌ Invalid form submission.")
            return redirect('dual_bin_file_upload')

    return render(request, 'fw_upgrade_upload.html', {'form': form})



#=======================================================================================================


@login_required(login_url='login')
def hups_bin_file_upload(request):
    if request.method == 'POST':  # Check if the request is a POST (form submitted)
        form = HUPSBinFileForm(request.POST, request.FILES)  # Bind form with POST data and uploaded files
        if form.is_valid():  # Check if the form is valid (i.e., passes all validation)
            device_ids = form.cleaned_data['device_ids']  # List of selected DeviceIDs
            uploaded_file = request.FILES['file']  # Extract the uploaded file from the request
            

            if uploaded_file.name != 'hups.bin':
                messages.warning(request, "⚠️HUPS filename should be 'hups.bin'")
                return redirect('hups_bin_file_upload')

            file_upload_time = timezone.now()

            # Define the directory path where the firmware file will be saved
            directory = os.path.join(settings.BASE_DIR, 'firmware_uploads' , 'FW_hups')

            # Check if the directory does not exist, and create it if needed
            if not os.path.exists(directory):  # If the 'firmware_uploads' folder does not exist
                os.makedirs(directory)  # Create the directory

            # Define the full path for saving the uploaded file (always saved as 'Upload_file.bin')
            file_path = os.path.join(directory, 'hups.bin')

            print('file_path', file_path)  # Debug print to show where the file will be saved

            # Get the expected size of the uploaded file
            expected_size = uploaded_file.size  # Size in bytes

            # Initialize actual bytes written
            written_size = 0
            
            # Save the uploaded file to the server in chunks (to handle large files efficiently)
            with open(file_path, 'wb+') as destination:  # Open the destination file in binary write mode
                for chunk in uploaded_file.chunks():  # Iterate through file chunks
                    destination.write(chunk)  # Write each chunk to the file
                    written_size += len(chunk)  # Accumulate bytes written

            # # Compare written size with expected size
            # if written_size == expected_size:

            #     for device_id in device_ids:
            #         try:
            #             FirmwareUpgrade.objects.filter(DeviceID=device_id).update(fw_hups_bit=True,fw_upgrade_hups=timezone.now())
            #         except:
            #             pass

            #     messages.success(request,f"✅ File uploaded to server successfully for DeviceID - {device_ids}.")

            # else:
            #     print("❌ Upload incomplete! Expected:", expected_size, "bytes, Written:", written_size, "bytes")
            #     messages.error(request,"❌ File Upload Failed!!")


            if written_size == expected_size:

                fw_ins_hups = FirmwareUpgrade.objects.filter(DeviceID__in=device_ids)
                
                fw_true_hups = fw_ins_hups.filter(fw_hups_bit = True).values_list('DeviceID', flat = True)
                if fw_true_hups:
                    messages.warning(request, f"⚠️ DeviceID(s) {list(fw_true_hups)} already has a pending hups upgrade. Please wait for confirmation before uploading again.")

                fw_false_hups = fw_ins_hups.filter(fw_hups_bit = False)

                fw_false_hups_list = list(fw_false_hups.values_list('DeviceID', flat = True))

                fw_false_hups.update(fw_hups_bit=True, fw_upgrade_hups=file_upload_time)


                if fw_false_hups_list:
                    obj_lst = [FirmwareUpgradeLogs(DeviceID = deviceid,file_type = 'HUPS',file_name = uploaded_file.name,upload_time = file_upload_time,) for deviceid in fw_false_hups_list]
                    FirmwareUpgradeLogs.objects.bulk_create(obj_lst)

                    messages.success(request, f"✅ HUPS file uploaded to server successfully for DeviceID - {fw_false_hups_list}.")
            else:
                    messages.error(request, "❌ HUPS file upload failed!")




            # Render the same page again with a success/failure message and the form
            return redirect('hups_bin_file_upload')
    else:
        # If GET request, instantiate an empty form (to display upload page)
        form = HUPSBinFileForm()

    # Render the template with the empty or bound form
    return render(request, 'fw_HUPS_upgrade.html', {'form': form})


#=======================================================================================================




#METHOD 2 - through GET


#=======================================================================================================


@require_GET  # Only allow GET requests
def controller_download_file(request):
    """
    A view that allows clients to download a file from the server using GET request.
    Example: controller_download/?filename=exicom_boot.bin
    """

    # Get the file name from the GET parameter ?filename=
    filename = request.GET.get('filename')

    # If no filename is provided, return a 404 error
    if not filename:
        raise Http404("Filename parameter is missing.")

    # Set the directory path where your files are stored
    file_directory = os.path.join(settings.BASE_DIR, 'latest_fw_file','controller')  # myfiles/ folder in base directory

    # Build the full path to the file
    file_path = os.path.join(file_directory, filename)

    # Check if the file actually exists
    if not os.path.exists(file_path):
        raise Http404("File not found.")

    # Return the file as a response with appropriate headers for downloading
    return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=filename)


#=======================================================================================================


@require_GET  # Only allow GET requests
def processor_download_file(request):
    """
    A view that allows clients to download a file from the server using GET request.
    Example: processor_download/?filename=output
    """

    # Get the file name from the GET parameter ?filename=
    filename = request.GET.get('filename')

    # If no filename is provided, return a 404 error
    if not filename:
        raise Http404("Filename parameter is missing.")

    # Set the directory path where your files are stored
    file_directory = os.path.join(settings.BASE_DIR, 'latest_fw_file','processor')  # myfiles/ folder in base directory

    # Build the full path to the file
    file_path = os.path.join(file_directory, filename)

    # Check if the file actually exists
    if not os.path.exists(file_path):
        raise Http404("File not found.")

    # Return the file as a response with appropriate headers for downloading
    return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=filename)


#=======================================================================================================


@require_GET  # Only allow GET requests
def hups_download_file(request):
    """
    A view that allows clients to download a file from the server using GET request.
    Example: hups_download/?filename=hups.bin
    """

    # Get the file name from the GET parameter ?filename=
    filename = request.GET.get('filename')

    # If no filename is provided, return a 404 error
    if not filename:
        raise Http404("Filename parameter is missing.")

    # Set the directory path where your files are stored
    file_directory = os.path.join(settings.BASE_DIR, 'firmware_uploads','FW_hups')  # myfiles/ folder in base directory

    # Build the full path to the file
    file_path = os.path.join(file_directory, filename)

    # Check if the file actually exists
    if not os.path.exists(file_path):
        raise Http404("File not found.")

    # Return the file as a response with appropriate headers for downloading
    return FileResponse(open(file_path, 'rb'), as_attachment=True, filename=filename)


#=======================================================================================================



from django.http import HttpResponse


def reset(request):
    FirmwareUpgrade.objects.update(fw_processor_bit=False)
    FirmwareUpgrade.objects.update(fw_controller_bit=False)
    FirmwareUpgrade.objects.update(fw_hups_bit=False)
    return HttpResponse('OK')

#=======================================================================================================


@login_required(login_url='login')
def firmware_upgrade_logs(request):
    return render(request, 'firmware_upgrade_logs.html')


# def firmware_upgrade_logs_api(request):
#     # Get file_type from GET params or default to "Controller"
#     file_type = request.GET.get('file_type', 'Controller')

#     # Fetch top 50 records filtered by selected file_type, ordered by latest upload
#     logs = FirmwareUpgradeLogs.objects.filter(file_type__iexact=file_type).order_by('-id')

#     # Serialize data to list of dictionaries
#     logs_data = []
#     for log in logs:
#         logs_data.append({
#             'DeviceID': log.DeviceID,
#             'file_type': log.file_type,
#             'file_name': log.file_name,
#             'upload_time': log.upload_time.strftime('%Y-%m-%d %H:%M:%S'),
#             'completion_time': log.completion_time.strftime('%Y-%m-%d %H:%M:%S') if log.completion_time else None
#         })

#     # Return JSON response
#     return JsonResponse({
#         'logs': logs_data,
#         'selected_type': file_type
#     })


def firmware_upgrade_logs_api(request):
    # ✅ Get file_type from the request query params; use "Controller" as default if not provided
    file_type = request.GET.get('file_type', 'Controller')

    # ✅ Query all matching records from DB using case-insensitive match on file_type
    # ✅ Use .values() to avoid creating model instances and fetch only required fields as dicts
    logs_qs = FirmwareUpgradeLogs.objects.filter(
        file_type__iexact=file_type  # Case-insensitive filter
    ).order_by('-id').values( 
        'DeviceID', 'file_type', 'file_name', 'upload_time', 'completion_time'
    )

    # ✅ Convert queryset to list of dicts with formatted datetime fields
    # ✅ Use list comprehension to format datetimes efficiently
    logs_data = [
        {
            'DeviceID': log['DeviceID'],  # Extract DeviceID from each log dict
            'file_type': log['file_type'],  # Extract file_type
            'file_name': log['file_name'],  # Extract file_name
            'upload_time': log['upload_time'].strftime('%Y-%m-%d %H:%M:%S') 
                if log['upload_time'] else None,  # Format upload_time if available
            'completion_time': log['completion_time'].strftime('%Y-%m-%d %H:%M:%S') 
                if log['completion_time'] else None  # Format completion_time if available
        }
        for log in logs_qs  # Efficiently iterate over the queryset of dicts
    ]

    # ✅ Return all logs as a JSON response, including the selected file type
    return JsonResponse({
        'logs': logs_data,  # List of all logs (formatted)
        'selected_type': file_type  # Echo the selected file type
    })


#=======================================================================================================