"""Aloqa sahifasi va murojaat formalari."""

import re

from django import forms

from .models import ContactMessage, StudentAppeal

INPUT_CLASS = (
    'w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-900 '
    'focus:border-[#0F2942] focus:outline-none focus:ring-2 focus:ring-[#0F2942]/20'
)


class StudentAppealForm(forms.ModelForm):
    """Dekanatga onlayn murojaat yuborish formasi (validatsiya bilan)."""

    class Meta:
        model = StudentAppeal
        fields = ['full_name', 'status_or_group', 'contact', 'topic', 'message']
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Masalan: Alisher Karimov', 'class': INPUT_CLASS}),
            'status_or_group': forms.TextInput(
                attrs={'placeholder': 'Masalan: DI-21 guruh talabasi yoki Ota-ona', 'class': INPUT_CLASS}
            ),
            'contact': forms.TextInput(
                attrs={'placeholder': '+998 90 123 45 67 yoki @username', 'class': INPUT_CLASS}
            ),
            'topic': forms.Select(attrs={'class': INPUT_CLASS}),
            'message': forms.Textarea(
                attrs={
                    'rows': 4,
                    'placeholder': 'Murojaatingiz mazmunini batafsil yozing...',
                    'class': INPUT_CLASS,
                }
            ),
        }

    def clean_full_name(self):
        value = self.cleaned_data['full_name'].strip()
        if len(value) < 3:
            raise forms.ValidationError("Iltimos, to'liq F.I.Sh. kiriting (kamida 3 ta belgi).")
        return value

    def clean_contact(self):
        value = self.cleaned_data['contact'].strip()
        is_telegram = value.startswith('@') and len(value) >= 4 and ' ' not in value
        digits = re.sub(r'\D', '', value)
        is_phone = len(digits) >= 7
        if not (is_telegram or is_phone):
            raise forms.ValidationError(
                'To‘g‘ri telefon raqami (+998...) yoki Telegram username (@username) kiriting.'
            )
        return value

    def clean_message(self):
        value = self.cleaned_data['message'].strip()
        if len(value) < 10:
            raise forms.ValidationError('Xabar matni kamida 10 ta belgidan iborat bo‘lishi kerak.')
        return value


class ContactForm(forms.ModelForm):
    """Eski aloqa formasi (moslik uchun saqlangan)."""

    class Meta:
        model = ContactMessage
        fields = ['full_name', 'email', 'phone', 'subject', 'message']
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Masalan: Alisher Karimov', 'class': INPUT_CLASS}),
            'email': forms.EmailInput(attrs={'placeholder': 'name@example.uz', 'class': INPUT_CLASS}),
            'phone': forms.TextInput(attrs={'placeholder': '+998 90 123 45 67', 'class': INPUT_CLASS}),
            'subject': forms.TextInput(attrs={'placeholder': 'Murojaat mavzusi', 'class': INPUT_CLASS}),
            'message': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Savol yoki taklifingizni yozing...', 'class': INPUT_CLASS}),
        }
