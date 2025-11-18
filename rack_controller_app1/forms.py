from django import forms
from .models import UserToDeviceMapping,UserLoginDetails
from django.core.validators import RegexValidator


class UserToDeviceMappingForm(forms.ModelForm):
    # Dropdown for selecting user_id from LoginDetails
    username = forms.ModelChoiceField(
        queryset=UserLoginDetails.objects.all(),
        label="Username",
        required=True,
        help_text="Select a user from existing LoginDetails records"
    )

    # Multiple choice field for selecting multiple DeviceIDs
    DeviceID = forms.CharField(
        widget=forms.TextInput(attrs={'placeholder': 'Enter Device IDs separated by commas'}),
        label="Device IDs",
        help_text="Type device IDs separated by commas (e.g., 1230, 4560, 7890)",
        validators=[
            RegexValidator(
                regex=r'^\d+(,\d+)*$',  # Regular expression to allow numbers separated by commas
                message="Only numeric Device IDs separated by commas are allowed, in the format: 123,456,789"
            )
        ]
    )

    class Meta:
        model = UserToDeviceMapping
        fields = ['username', 'DeviceID']
