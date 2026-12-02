from django import forms


class DeletionRequestForm(forms.Form):
    email = forms.EmailField(max_length=254, widget=forms.EmailInput(attrs={
        'autocomplete': 'email', 'inputmode': 'email', 'required': True,
    }))
    details = forms.CharField(required=False, max_length=1500,
                              widget=forms.Textarea(attrs={'rows': 4}))
    confirm = forms.BooleanField(required=True)
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, language='tr', **kwargs):
        super().__init__(*args, **kwargs)
        en = language == 'en'
        self.fields['email'].label = 'Account email' if en else 'Hesabının e-posta adresi'
        self.fields['details'].label = 'Additional information (optional)' if en else 'Ek bilgi (isteğe bağlı)'
        self.fields['confirm'].label = (
            'I request deletion of my Rux Family Safe account and associated personal data.' if en else
            'Rux Family Safe hesabımın ve ilişkili kişisel verilerimin silinmesini istiyorum.'
        )
        for field in self.fields.values():
            field.error_messages['required'] = 'This field is required.' if en else 'Bu alan gerekli.'
        self.fields['email'].error_messages['invalid'] = (
            'Enter a valid email address.' if en else 'Geçerli bir e-posta adresi yaz.'
        )
