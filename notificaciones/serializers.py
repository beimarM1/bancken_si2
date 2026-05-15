from rest_framework import serializers
from .models import DispositivoUsuario

class DispositivoSerializer(serializers.ModelSerializer):
    class Meta:
        model = DispositivoUsuario
        fields = ['fcm_token', 'plataforma']

    def create(self, validated_data):
        usuario = self.context['request'].user
        dispositivo, _ = DispositivoUsuario.objects.update_or_create(
            fcm_token=validated_data['fcm_token'],
            defaults={
                'usuario': usuario,
                'plataforma': validated_data.get('plataforma', 'android')
            }
        )
        return dispositivo