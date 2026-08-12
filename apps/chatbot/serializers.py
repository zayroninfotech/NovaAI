from rest_framework import serializers
from .models import ChatSession, Message


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "tokens_used", "response_time_ms",
                  "sources", "feedback", "created_at"]
        read_only_fields = ["id", "tokens_used", "response_time_ms", "sources", "created_at"]


class ChatSessionSerializer(serializers.ModelSerializer):
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = ChatSession
        fields = ["id", "title", "status", "model_used", "message_count",
                  "total_tokens", "created_at", "updated_at", "last_message"]
        read_only_fields = ["id", "message_count", "total_tokens", "created_at", "updated_at"]

    def get_last_message(self, obj):
        last = obj.messages.filter(role="assistant").last()
        if last:
            return {"content": last.content[:100], "created_at": last.created_at}
        return None


class ChatSessionDetailSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = ChatSession
        fields = ["id", "title", "status", "model_used", "system_prompt",
                  "message_count", "total_tokens", "created_at", "updated_at", "messages"]


class ChatSessionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatSession
        fields = ["title", "model_used", "system_prompt"]

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class SendMessageSerializer(serializers.Serializer):
    message = serializers.CharField(min_length=1, max_length=10000)
    session_id = serializers.UUIDField(required=False, allow_null=True)
    model = serializers.CharField(required=False, default="llama3")
    stream = serializers.BooleanField(required=False, default=False)
    use_knowledge_base = serializers.BooleanField(required=False, default=True)


class MessageFeedbackSerializer(serializers.Serializer):
    feedback = serializers.ChoiceField(choices=["like", "dislike"])
