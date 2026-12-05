from rest_framework import serializers


class MessageSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=["success", "error", "warning", "info"])
    message = serializers.CharField()


class Message:
    def __init__(self, type, message):
        self.type = type
        self.message = message

    def show_message(self):
        data = {
            "type": self.type,
            "message": self.message,
        }

        serializer = MessageSerializer(data=data)
        serializer.is_valid(raise_exception=True)

        return serializer.validated_data
