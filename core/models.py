from django.conf import settings
from django.db import models




class WishMap(models.Model):
    class BackgroundType(models.TextChoices):
        COLOR = "color", "Цвет"
        GRADIENT = "gradient", "Градиент"
        IMAGE = "image", "Изображение"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="maps",
    )
    title = models.CharField("Название карты", max_length=100)
    background_type = models.CharField(
        "Тип фона",
        max_length=16,
        choices=BackgroundType.choices,
        default=BackgroundType.COLOR,
    )
    background_value = models.CharField(
        "Значение фона",
        max_length=255,
        default = "#FAFAFD",
    )
    background_image = models.ImageField(
        "Фоновое изображение",
        upload_to="map_backgrounds/",
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def progress_percent(self):
        goals = list(
            self.cards.filter(element_type=WishCard.ElementType.GOAL).prefetch_related("steps")
        )
        if not goals:
            return 0
        return round(sum(g.progress_percent for g in goals) / len(goals))

    def __str__(self):
        return self.title


class WishCard(models.Model):
    class LifeSphere(models.TextChoices):
        HEALTH = "health", "Здоровье"
        STUDY = "study", "Учёба"
        CAREER = "career", "Карьера"
        FINANCE = "finance", "Финансы"
        RELATIONSHIPS = "relationships", "Отношения"
        HOBBIES = "hobbies", "Хобби"
        TRAVEL = "travel", "Путешествия"

    class ElementType(models.TextChoices):
        GOAL = "goal", "Карточка цели"
        TEXT = "text", "Текстовый блок"
        PHOTO = "photo", "Фото"

    class GoalStatus(models.TextChoices):
        ACTIVE = "active", "Активна"
        ACHIEVED = "achieved", "Достигнута"

    wish_map = models.ForeignKey(
        WishMap,
        on_delete=models.CASCADE,
        related_name="cards",
    )
    element_type = models.CharField(
        "Тип элемента",
        max_length=16,
        choices=ElementType.choices,
        default=ElementType.GOAL,
    )
    title = models.CharField("Название", max_length=100, blank=True)
    description = models.TextField("Описание", blank=True)
    category = models.CharField(
        "Сфера жизни",
        max_length=32,
        choices=LifeSphere.choices,
        default=LifeSphere.CAREER,
    )
    status = models.CharField(
        "Статус цели",
        max_length=16,
        choices=GoalStatus.choices,
        default=GoalStatus.ACTIVE,
    )
    image = models.ImageField(
        "Изображение",
        upload_to="cards/",
        blank=True,
        null=True,
    )

    offset_x = models.FloatField("Координата X", default=100)
    offset_y = models.FloatField("Координата Y", default=100)
    width = models.FloatField("Ширина", default=240)
    height = models.FloatField("Высота", default=280)
    rotation = models.FloatField("Поворот (градусы)", default=0)
    z_index = models.IntegerField("Слой", default=1)

    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def progress_percent(self):
        total = self.steps.count()
        if total == 0:
            return 0
        done = self.steps.filter(status=GoalStep.StepStatus.DONE).count()
        return round((done / total) * 100)

    def __str__(self):
        return self.title or f"Элемент #{self.pk}"


class GoalStep(models.Model):
    class StepStatus(models.TextChoices):
        NOT_STARTED = "not_started", "Не начат"
        IN_PROGRESS = "in_progress", "В процессе"
        DONE = "done", "Выполнен"

    card = models.ForeignKey(
        WishCard,
        on_delete=models.CASCADE,
        related_name="steps",
    )
    title = models.CharField("Шаг", max_length=300)
    status = models.CharField(
        "Статус",
        max_length=16,
        choices=StepStatus.choices,
        default=StepStatus.NOT_STARTED,
    )
    due_date = models.DateField("Срок выполнения", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

