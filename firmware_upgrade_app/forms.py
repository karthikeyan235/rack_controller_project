from django import forms
from rack_controller_app1.models import FirmwareUpgrade


class BinFileForm(forms.Form):
    device_ids = forms.MultipleChoiceField(
        choices=[],  # Will be populated in __init__
        widget=forms.SelectMultiple(attrs={'size': 10}),  # Or use CheckboxSelectMultiple()
        label='Select Device IDs'
    )
    processor_file = forms.FileField(required=False)
    controller_file = forms.FileField(required=False)

    def __init__(self, *args, **kwargs):
        super(BinFileForm, self).__init__(*args, **kwargs)
        # Load DeviceID list dynamically
        self.fields['device_ids'].choices = FirmwareUpgrade.objects.values_list('DeviceID', 'DeviceID')


class HUPSBinFileForm(forms.Form):
    device_ids = forms.MultipleChoiceField(
        choices=[],  # Will be populated in __init__
        widget=forms.SelectMultiple(attrs={'size': 10}),  # Or use CheckboxSelectMultiple()
        label='Select Device IDs'
    )
    file = forms.FileField(label='Select a file')

    def __init__(self, *args, **kwargs):
        super(HUPSBinFileForm, self).__init__(*args, **kwargs)
        # Load DeviceID list dynamically
        self.fields['device_ids'].choices = FirmwareUpgrade.objects.values_list('DeviceID', 'DeviceID')
