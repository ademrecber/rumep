from django import forms


class ParticipationForm(forms.Form):
    app = forms.ChoiceField()
    email = forms.EmailField(max_length=254)
    consent = forms.BooleanField()
    website = forms.CharField(required=False, max_length=100)

    def __init__(self, *args, apps, checking=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['app'].choices = [(app['id'], app['name']) for app in apps]
        self.fields['consent'].required = not checking
