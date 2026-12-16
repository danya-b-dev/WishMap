from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.utils.dateparse import parse_date
from django.core.files.base import ContentFile
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.db.models import Count
from django.utils import timezone

import json
import base64
import uuid
from datetime import date, timedelta

from .forms import LoginForm, RegisterForm, WishMapForm, WishCardForm
from .models import GoalStep, WishCard, WishMap
from .services.ai import generate_single_goal_image, generate_goal_steps, improve_goal_smart


User = get_user_model()



def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        user = User.objects.create_user(
            username = email,
            email = email,
            password = form.cleaned_data["password1"],
        )
        login(request, user)
        return redirect("dashboard")

    return render(request, "core/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        password = form.cleaned_data["password"]
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Неверный email или пароль.")

    return render(request, "core/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def profile_view(request):
    return render(request, "core/profile.html")


@login_required
@require_POST
def delete_account_view(request):
    user = request.user
    logout(request)
    user.delete()
    return redirect("register")





@login_required
def dashboard_view(request):
    maps = WishMap.objects.filter(user=request.user).order_by("-updated_at")
    upcoming_steps = (
        GoalStep.objects.filter(card__wish_map__user=request.user)
        .exclude(status=GoalStep.StepStatus.DONE)
        .select_related("card", "card__wish_map")
        .order_by("due_date", "created_at")[:5]
    )
    all_goals = WishCard.objects.filter(
        wish_map__user=request.user,
        element_type=WishCard.ElementType.GOAL,
    ).prefetch_related("steps")
    overall_progress = (
        round(sum(g.progress_percent for g in all_goals) / len(all_goals))
        if all_goals
        else 0
    )

    return render(
        request,
        "core/dashboard.html",
        {
            "maps": maps,
            "upcoming_steps": upcoming_steps,
            "form": WishMapForm(),
            "spheres": WishCard.LifeSphere.choices,
            "overall_progress": overall_progress,
        },
    )

@login_required
@require_POST
def create_map_view(request):
    form = WishMapForm(request.POST, request.FILES)
    if form.is_valid():
        wish_map = form.save(commit=False)
        wish_map.user = request.user
        wish_map.save()

        if form.cleaned_data["template"] == "starter":
            WishCard.objects.bulk_create([
                WishCard(
                    wish_map = wish_map,
                    title = "Регулярный спорт",
                    category = WishCard.LifeSphere.HEALTH,
                    offset_x = 80,
                    offset_y = 80,
                ),
                WishCard(
                    wish_map = wish_map,
                    title = "Профессиональный рост",
                    category = WishCard.LifeSphere.CAREER,
                    offset_x = 360,
                    offset_y = 120,
                ),
                WishCard(
                    wish_map = wish_map,
                    title = "Путешествие мечты",
                    category = WishCard.LifeSphere.TRAVEL,
                    offset_x = 640,
                    offset_y = 80,
                ),
            ])

        return redirect("map_editor", map_id=wish_map.id)

    messages.error(request, "Проверьте корректность полей карты.")
    return redirect("dashboard")


@login_required
@require_POST
def delete_map_view(request, map_id):
    wish_map = get_object_or_404(WishMap, id=map_id, user=request.user)
    wish_map.delete()
    return redirect("dashboard")


@login_required
@require_POST
def update_map_bg_api(request, map_id):
    wish_map = get_object_or_404(WishMap, id=map_id, user=request.user)
    bg_type = request.POST.get("background_type", wish_map.background_type)
    bg_value = request.POST.get("background_value", wish_map.background_value)
    bg_image = request.FILES.get("background_image")

    if bg_image and bg_type == WishMap.BackgroundType.IMAGE:
        if bg_image.size > 10 * 1024 * 1024 or bg_image.content_type not in ("image/jpeg", "image/png", "image/webp"):
            return JsonResponse({"error": "Разрешены JPG/PNG/WebP до 10 МБ."}, status=400)
        wish_map.background_image = bg_image
        bg_type = WishMap.BackgroundType.IMAGE

    if bg_type in WishMap.BackgroundType.values:
        wish_map.background_type = bg_type
    wish_map.background_value = bg_value
    wish_map.save()

    return JsonResponse({
        "background_type": wish_map.background_type,
        "background_value": wish_map.background_value,
        "background_image_url": wish_map.background_image.url if wish_map.background_image else "",
    })



@login_required
def map_editor_view(request, map_id):
    wish_map = get_object_or_404(WishMap, id=map_id, user=request.user)
    cards = wish_map.cards.prefetch_related("steps").all()
    return render(
        request,
        "core/map_editor.html",
        {
            "wish_map": wish_map,
            "cards": cards,
            "card_form": WishCardForm(),
            "spheres": WishCard.LifeSphere.choices,
        },
    )

@login_required
@require_POST
def create_card_view(request, map_id):
    wish_map = get_object_or_404(WishMap, id=map_id, user=request.user)
    form = WishCardForm(request.POST, request.FILES)
    if form.is_valid():
        card = form.save(commit=False)
        card.wish_map = wish_map
        card.z_index = wish_map.cards.count() + 1
        card.save()
    else:
        for errors in form.errors.values():
            for err in errors:
                messages.error(request, err)
    return redirect("map_editor", map_id=wish_map.id)


@login_required
@require_POST
def transform_card_api(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    data = json.loads(request.body)

    for field in ("offset_x", "offset_y", "width", "height", "rotation", "z_index"):
        if field in data:
            setattr(card, field, data[field])

    card.save(update_fields=["offset_x", "offset_y", "width", "height", "rotation", "z_index"])
    return JsonResponse({"ok": True})


@login_required
@require_POST
def delete_card_view(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    map_id = card.wish_map_id
    card.delete()
    return redirect("map_editor", map_id=map_id)



@login_required
def card_detail_api(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    steps = [
        {
            "id": s.id,
            "title": s.title,
            "status": s.status,
            "due_date": s.due_date.isoformat() if s.due_date else "",
        }
        for s in card.steps.order_by("created_at")
    ]
    return JsonResponse({
        "id": card.id,
        "title": card.title,
        "description": card.description,
        "progress_percent": card.progress_percent,
        "steps": steps,
        "status": card.status,
    })

@login_required
@require_POST
def update_card_status_api(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    data = json.loads(request.body)
    status = data.get("status")
    if status not in WishCard.GoalStatus.values:
        return JsonResponse({"error": "Некорректный статус"}, status=400)
    card.status = status
    card.save(update_fields=["status"])
    return JsonResponse({"status": card.status, "status_label": card.get_status_display()})


@login_required
@require_POST
def create_step_api(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    data = json.loads(request.body)
    title = (data.get("title") or "").strip()
    if not title:
        return JsonResponse({"error": "Название шага не может быть пустым"}, status=400)

    step = GoalStep.objects.create(
        card=card,
        title=title,
        due_date=parse_date(data["due_date"]) if data.get("due_date") else None,
    )
    return JsonResponse({
        "step": {
            "id": step.id,
            "title": step.title,
            "status": step.status,
            "due_date": step.due_date.isoformat() if step.due_date else "",
        },
        "progress_percent": card.progress_percent,
    })


@login_required
@require_POST
def update_step_api(request, step_id):
    step = get_object_or_404(GoalStep, id=step_id, card__wish_map__user=request.user)
    data = json.loads(request.body)

    if "title" in data:
        title = (data["title"] or "").strip()
        if title:
            step.title = title
    if "status" in data and data["status"] in GoalStep.StepStatus.values:
        step.status = data["status"]
    if "due_date" in data:
        step.due_date = parse_date(data["due_date"]) if data["due_date"] else None

    step.save()
    return JsonResponse({"progress_percent": step.card.progress_percent})


@login_required
@require_POST
def delete_step_api(request, step_id):
    step = get_object_or_404(GoalStep, id=step_id, card__wish_map__user=request.user)
    card = step.card
    step.delete()
    return JsonResponse({"progress_percent": card.progress_percent})


@login_required
@require_POST
def ai_suggest_steps_api(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    try:
        raw_steps = generate_goal_steps(card.title, card.description)
    except Exception:
        return JsonResponse(
            {"error": "ИИ-сервис временно недоступен. Добавьте шаги вручную."},
            status=503,
        )

    today = date.today()
    steps = [
        {
            "title": s["title"],
            "due_date": (today + timedelta(days=s["days"])).isoformat(),
        }
        for s in raw_steps
    ]
    return JsonResponse({"steps": steps})


@login_required
@require_POST
def ai_smart_goal_api(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    try:
        smart = improve_goal_smart(card.title, card.description)
    except Exception:
        return JsonResponse(
            {"error": "Не удалось улучшить цель через ИИ."},
            status=503,
        )
    return JsonResponse(smart)


@login_required
@require_POST
def ai_update_card_text_api(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    data = json.loads(request.body)
    title = (data.get("title") or "").strip()
    if title:
        card.title = title[:100]
    if "description" in data:
        card.description = data["description"].strip()
    card.save(update_fields=["title", "description"])
    return JsonResponse({"title": card.title, "description": card.description})


@login_required
@require_POST
def ai_generate_images_api(request):
    data = json.loads(request.body)
    goal_text = (data.get("prompt") or "").strip()
    style_index = int(data.get("style_index", 0))

    if not goal_text:
        return JsonResponse({"error": "Введите текст цели для генерации."}, status=400)

    try:
        image = generate_single_goal_image(goal_text, style_index=style_index)
    except Exception:
        return JsonResponse(
            {"error": "Сервис генерации изображений недоступен. Загрузите своё фото."},
            status=503,
        )

    if not image:
        return JsonResponse(
            {"error": "ИИ не смог нарисовать изображение. Попробуйте ещё раз."},
            status=422,
        )

    return JsonResponse({"image": image})


@login_required
@require_POST
def ai_set_card_image_api(request, card_id):
    card = get_object_or_404(WishCard, id=card_id, wish_map__user=request.user)
    data = json.loads(request.body)
    data_url = data.get("image_data", "")

    if not data_url.startswith("data:image/webp;base64,"):
        return JsonResponse({"error": "Некорректный формат изображения."}, status=400)

    b64_str = data_url.split(",", 1)[1]
    img_bytes = base64.b64decode(b64_str)
    filename = f"ai_card_{card.id}_{uuid.uuid4().hex[:6]}.webp"

    card.image.save(filename, ContentFile(img_bytes), save=True)
    return JsonResponse({"image_url": card.image.url})






@login_required
def tracker_view(request):
    status_filter = request.GET.get("status", "")
    steps = (
        GoalStep.objects.filter(card__wish_map__user=request.user)
        .select_related("card", "card__wish_map")
        .order_by("due_date", "created_at")
    )
    if status_filter in GoalStep.StepStatus.values:
        steps = steps.filter(status=status_filter)

    return render(
        request,
        "core/tracker.html",
        {
            "steps": steps,
            "status_filter": status_filter,
            "status_choices": GoalStep.StepStatus.choices,
        },
    )


@login_required
def stats_view(request):
    goals = list(
        WishCard.objects.filter(
            wish_map__user=request.user,
            element_type=WishCard.ElementType.GOAL,
        ).prefetch_related("steps")
    )
    total_goals = len(goals)
    achieved_goals = sum(1 for g in goals if g.status == WishCard.GoalStatus.ACHIEVED)
    overall_progress = round(sum(g.progress_percent for g in goals) / total_goals) if total_goals else 0

    now = timezone.now()
    done_steps = GoalStep.objects.filter(
        card__wish_map__user=request.user,
        status=GoalStep.StepStatus.DONE,
    )
    done_week = done_steps.filter(created_at__gte=now - timedelta(days=7)).count()
    done_month = done_steps.filter(created_at__gte=now - timedelta(days=30)).count()

    sphere_stats = []
    for code, label in WishCard.LifeSphere.choices:
        sphere_goals = [g for g in goals if g.category == code]
        count = len(sphere_goals)
        avg_progress = round(sum(g.progress_percent for g in sphere_goals) / count) if count else 0
        sphere_stats.append({
            "code": code,
            "label": label,
            "goals_count": count,
            "progress": avg_progress,
        })

    return render(
        request,
        "core/stats.html",
        {
            "total_goals": total_goals,
            "achieved_goals": achieved_goals,
            "overall_progress": overall_progress,
            "done_total": done_steps.count(),
            "done_week": done_week,
            "done_month": done_month,
            "sphere_stats": sphere_stats,
        },
    )


@login_required
def profile_view(request):
    password_form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and password_form.is_valid():
        user = password_form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Пароль успешно изменён.")
        return redirect("profile")
    return render(request, "core/profile.html", {"password_form": password_form})


@login_required
def staff_dashboard_view(request):
    if not request.user.is_staff:
        messages.error(request, "Доступ только для администратора.")
        return redirect("dashboard")

    users = User.objects.annotate(maps_count=Count("maps")).order_by("-date_joined")
    summary = {
        "users_count": users.count(),
        "maps_count": WishMap.objects.count(),
        "goals_count": WishCard.objects.filter(element_type=WishCard.ElementType.GOAL).count(),
        "done_steps_count": GoalStep.objects.filter(status=GoalStep.StepStatus.DONE).count(),
    }
    return render(request, "core/staff.html", {"users": users, "summary": summary})


@login_required
@require_POST
def staff_toggle_user_view(request, user_id):
    if not request.user.is_staff:
        return redirect("dashboard")

    target_user = get_object_or_404(User, id=user_id)
    if target_user == request.user:
        messages.error(request, "Нельзя изменить свои права.")
        return redirect("staff_dashboard")

    action = request.POST.get("action")
    if action == "toggle_active":
        target_user.is_active = not target_user.is_active
        target_user.save(update_fields=["is_active"])
    elif action == "toggle_staff":
        target_user.is_staff = not target_user.is_staff
        target_user.save(update_fields=["is_staff"])

    return redirect("staff_dashboard")