from django.db import models


class Document(models.Model):
    title = models.CharField(max_length=200)
    source_file = models.FileField(upload_to="uploads/", blank=True, null=True)
    raw_text = models.TextField(blank=True)
    chunk_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class DocumentChunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="chunks")
    index = models.PositiveIntegerField()
    content = models.TextField()
    embedding = models.JSONField(blank=True, null=True)

    class Meta:
        ordering = ["index"]
        unique_together = ("document", "index")

    def __str__(self):
        return f"{self.document.title} — Chunk {self.index + 1}"


class ChatMessage(models.Model):
    ROLE_CHOICES = [("user", "User"), ("assistant", "Assistant")]

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=12, choices=ROLE_CHOICES)
    content = models.TextField()
    citations = models.JSONField(default=list, blank=True)
    mode = models.CharField(max_length=24, default="demo_fallback")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"[{self.role}] {self.content[:40]}"
