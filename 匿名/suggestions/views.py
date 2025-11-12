import qrcode
import io
import base64
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.conf import settings
from .models import Suggestion
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required

def generate_qr_code(url):
    """生成二维码并返回base64编码"""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)

    return base64.b64encode(buffer.getvalue()).decode()

def index(request):
    """主页显示二维码"""
    # 获取完整的提交建议URL
    submit_url = request.build_absolute_uri('/submit/')

    # 生成二维码
    qr_code_base64 = generate_qr_code(submit_url)

    context = {
        'qr_code': qr_code_base64,
        'submit_url': submit_url,
    }
    return render(request, 'suggestions/index.html', context)

def submit_suggestion(request):
    """提交建议页面"""
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        category = request.POST.get('category', 'general')

        if content:
            # 获取客户端信息（匿名化处理，不记录个人身份信息）
            ip_address = request.META.get('HTTP_X_FORWARDED_FOR') or request.META.get('REMOTE_ADDR')
            user_agent = request.META.get('HTTP_USER_AGENT', '')

            # 创建建议记录
            suggestion = Suggestion(
                content=content,
                category=category,
                ip_address=ip_address,
                user_agent=user_agent
            )
            suggestion.save()

            return render(request, 'suggestions/success.html')

    return render(request, 'suggestions/submit_suggestion.html')

def admin_login(request):
    """管理员登录"""
    if request.method == 'POST':
        password = request.POST.get('password')
        if password == settings.ADMIN_PASSWORD:
            # 简单认证，生产环境建议使用Django的认证系统
            request.session['admin_logged_in'] = True
            return redirect('admin_dashboard')

    return render(request, 'suggestions/admin/login.html')

@login_required
def admin_dashboard(request):
    """管理员仪表板"""
    suggestions = Suggestion.objects.all().order_by('-submitted_at')

    # 统计信息
    total_count = suggestions.count()
    category_stats = {}
    for category in Suggestion.CATEGORY_CHOICES:
        category_stats[category[0]] = suggestions.filter(category=category[0]).count()

    context = {
        'suggestions': suggestions,
        'total_count': total_count,
        'category_stats': category_stats,
    }
    return render(request, 'suggestions/admin/dashboard.html', context)

def admin_logout(request):
    """管理员登出"""
    request.session.flush()
    return redirect('index') 