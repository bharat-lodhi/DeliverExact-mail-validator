from django.shortcuts import render,redirect,get_object_or_404

from validator.models import MyUser,EmailValidation,ValidationSession
# Create your views here.


from django.utils.timezone import now

from django.db.models import Count, Q

from django.db.models import Max

from django.utils.timesince import timesince

from django.contrib import messages
from django.utils import timezone
from django.contrib.auth.hashers import make_password


def adminhome(request):
    today = now().date()

    # सिर्फ user accounts
    users = MyUser.objects.filter(role="user")
    users_count = users.count()

    # आज के validations
    today_validations = EmailValidation.objects.filter(created_at__date=today)

    total_emails = today_validations.count()
    total_sessions = ValidationSession.objects.filter(created_at__date=today).count()

    # Breakdown
    valid_count = today_validations.filter(status="valid").count()
    invalid_count = today_validations.filter(status="invalid").count()
    disposable_count = today_validations.filter(status="disposable").count()
    role_based_count = today_validations.filter(status="role_based").count()

    # Percentages (safe division)
    def percentage(part, whole):
        return round((part / whole) * 100, 2) if whole > 0 else 0
    
    


     # 🔹 सभी users के लिए initial credits का अंदाज़ा निकालना
    total_assigned = 0
    for user in users:
        total_validations = EmailValidation.objects.filter(user=user).count()
        initial_credits = user.credits + total_validations
        total_assigned += initial_credits

    percent_used_today = round((today_validations.count() / total_assigned) * 100, 2) if total_assigned > 0 else 0
    
    # 🔹 Recent 3 sessions
    recent_sessions = ValidationSession.objects.select_related("user").order_by("-created_at")[:3]
    for s in recent_sessions:
        s.time_ago = timesince(s.created_at) + " ago"
        s.completion_status = "Complete" if s.is_complete else "Pending"
    

    # 🔹 Recent 3 users 
    recent_users = MyUser.objects.filter(role="user").order_by("-created_at")[:3]

    for u in recent_users:
        u.time_ago = timesince(u.created_at) + " ago"



    context = {
        "users_count": users_count,
        "total_sessions": total_sessions,
        "total_emails": total_emails,
        "valid_count": valid_count,
        "invalid_count": invalid_count,
        "disposable_count": disposable_count,
        "role_based_count": role_based_count,
        "valid_percent": percentage(valid_count, total_emails),
        "invalid_percent": percentage(invalid_count, total_emails),
        "disposable_percent": percentage(disposable_count, total_emails),
        "role_based_percent": percentage(role_based_count, total_emails),
        "percent_used_today": percent_used_today,
        "recent_sessions": recent_sessions,
        "recent_users": recent_users,
    }

    return render(request, "admin/adminhome.html", context)





def user_management(request):
    if request.method == "GET":
        users = MyUser.objects.filter(role='user').order_by("-created_at")
        
        user_data = []
        for user in users:
            user_data.append({
                'id': user.id,  # ID like USR001
                'name': user.name,  # use name field
                'email': user.email,
                'join_date': user.created_at.strftime("%d %b %Y"),  # use created_at
                'credits_left': f"{user.credits:,}",  # Comma separated
            })
        return render(request, 'admin/user_management.html', {"users": user_data})
    
    return render(request, 'admin/user_management.html')


def add_user(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")
        role = request.POST.get("role", "user")
        credits = request.POST.get("credits", 200)

        # Password hash
        hashed_password = make_password(password)

        # Create user
        user = MyUser.objects.create(
            name=name,
            email=email,
            password=hashed_password,
            role=role,
            credits=int(credits),
            created_at=timezone.now()
        )

        messages.success(request, f"User '{user.name}' added successfully!")
        return redirect("user_management")
    
    # GET request
    return render(request, "admin/add_user.html")


from django.http import Http404

def edit_user(request):
    # सिर्फ query parameter से user_id लें
    user_id = request.GET.get('user_id')
    if not user_id:
        raise Http404("User ID is required")
    
    try:
        user_id = int(user_id)
        user = get_object_or_404(MyUser, id=user_id)
    except (ValueError, TypeError):
        raise Http404("Invalid User ID")
    
    if request.method == "POST":
        user.name = request.POST.get("name")
        user.email = request.POST.get("email")
        user.role = request.POST.get("role", user.role)
        user.credits = request.POST.get("credits", user.credits)

        # Agar password diya gaya h to hi update karo
        password = request.POST.get("password")
        if password:
            user.password = make_password(password)

        user.save()
        messages.success(request, f"User '{user.name}' updated successfully!")
        return redirect("user_management")

    # GET request
    return render(request, "admin/edit_user.html", {"user": user})


def delete_user(request, user_id):
    user = get_object_or_404(MyUser, id=user_id)

    if request.method == "POST":
        user.delete()
        messages.success(request, f"User '{user.name}' deleted successfully!")
        return redirect("user_management")

    # Agar GET se aaye to ek confirmation page dikhao
    return render(request, "admin/delete_user.html", {"user": user})


from django.contrib.auth import login

def login_as_user(request, user_id):
    user = get_object_or_404(MyUser, id=user_id)
    request.session["impersonated_user_id"] = user.id
    messages.success(request, f"You are now logged in as {user.name}")
    return redirect("/validator/")





def credit_management(request):
    return render(request,'admin/credit_management.html')

def email_validation(request):
    return render(request,'admin/email_validation.html')

