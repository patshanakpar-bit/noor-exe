# ==============================================================================
# تطبيق "نور" (Noor EGX Scanner & Alert System)
# الإصدار: 1.0 (مخصص لنظام Android 11 / واجهة Realme UI V2.0 / هاتف Realme 6i)
# الوظيفة: رصد وحساب إشارات البورصة المصرية وتنبيهات الشراء بالدفعات (DCA)
# ==============================================================================

import os
import time
import requests
import datetime
from typing import Dict, List, Any

# ------------------------------------------------------------------------------
# 1. إعدادات القائمة المعتمدة (18 أصلاً حصرياً)
# ------------------------------------------------------------------------------
APP_NAME = "تطبيق نور"
WATCHLIST = [
    "AIDC", "AIHC", "ARAB", "ASPI", "BIGP", "COPR", "GDWA", "GGCC", 
    "IEEC", "INEG", "KRDI", "LUTS", "MOED", "OFH", "PHGC", "SPMD", 
    "UNIP", "T70"
]

# خيارات استراتيجية إدارة السيولة والتداول (DCA)
STRATEGY_CONFIG = {
    "target_pct": 0.06,       # هدف الربح: +6%
    "stop_loss_pct": -0.03,   # حد وقف الخسارة: -3%
    "tranche_1_pct": 0.20,    # الدفعة الأولى عند الدخول: 20%
    "tranche_2_pct": 0.30,    # التبريد الأول (عند -2.5%): 30%
    "tranche_2_dip": -0.025,
    "tranche_3_pct": 0.50,    # التبريد الثاني والأخير (عند -5.0%): 50%
    "tranche_3_dip": -0.050,
    "execution_window_min": 15, # صلاحية التنبيه للتنفيذ عبر Thndr
    "holding_period": "2 إلى 3 أيام (تسوية T+2)"
}

# ------------------------------------------------------------------------------
# 2. كود تجاوز قيود البطارية والعمل بالخلفية لـ Android 11 & Realme UI
# ------------------------------------------------------------------------------
def setup_android_permissions():
    """
    استدعاء إعدادات الأندرويد برمجياً لاستثناء التطبيق من تحسين البطارية
    وتوجيه المستخدم لشاشة Auto-start في واجهة Realme UI
    """
    try:
        from jnius import autoclass
        PythonActivity = autoclass('org.kivy.android.PythonActivity')
        Intent = autoclass('android.content.Intent')
        Settings = autoclass('android.provider.Settings')
        Uri = autoclass('android.net.Uri')
        ComponentName = autoclass('android.content.ComponentName')
        Context = autoclass('android.content.Context')

        activity = PythonActivity.mActivity
        package_name = activity.getPackageName()

        # 1. طلب إعفاء البطارية تلقائياً
        power_manager = activity.getSystemService(Context.POWER_SERVICE)
        if not power_manager.isIgnoringBatteryOptimizations(package_name):
            intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
            intent.setData(Uri.parse(f"package:{package_name}"))
            activity.startActivity(intent)

        # 2. فتح إعدادات التشغيل التلقائي (Auto-Start) الخاصة بواجهة Realme / OPPO
        try:
            autostart_intent = Intent()
            autostart_intent.setComponent(ComponentName(
                "com.coloros.safecenter", 
                "com.coloros.safecenter.permission.startup.StartupAppListActivity"
            ))
            activity.startActivity(autostart_intent)
        except Exception:
            pass
    except Exception as e:
        print(f"بيئة التشغيل ليست أندرويد مباشرة أو متعذرة: {e}")

# ------------------------------------------------------------------------------
# 3. محرك تحليل البيانات والإشارات اللحظية
# ------------------------------------------------------------------------------
class NoorAnalysisEngine:
    def __init__(self, watchlist: List[str]):
        self.watchlist = watchlist
        self.last_alerts = {}  # لمنع تكرار التنبيه لنفس السهم خلال فترة التبريد

    def calculate_indicators(self, symbol: str, current_price: float, rsi: float, volume_ratio: float) -> Dict[str, Any]:
        """
        فحص شروط الإشارة الحسابية (+6% هدف، -3% وقف، خطة التبريد 20/30/50)
        """
        # شرط الدخول: RSI متزن (48-68) ومضاعف حجم التداول >= 2.5x
        is_signal_valid = (48 <= rsi <= 68) and (volume_ratio >= 2.5)
        
        target_price = round(current_price * (1 + STRATEGY_CONFIG["target_pct"]), 2)
        stop_price = round(current_price * (1 + STRATEGY_CONFIG["stop_loss_pct"]), 2)
        
        dip1_price = round(current_price * (1 + STRATEGY_CONFIG["tranche_2_dip"]), 2)
        dip2_price = round(current_price * (1 + STRATEGY_CONFIG["tranche_3_dip"]), 2)

        return {
            "symbol": symbol,
            "current_price": current_price,
            "is_valid": is_signal_valid,
            "target_price": target_price,
            "stop_price": stop_price,
            "dip1_price": dip1_price,
            "dip2_price": dip2_price,
            "rsi": rsi,
            "volume_ratio": volume_ratio
        }

    def generate_push_banner_text(self, data: Dict[str, Any]) -> str:
        """
        صياغة نص الإشعار المباشر لشاشة القفل (Push Banner) المعتمد لتطبيق نور
        """
        banner_text = (
            f"🎯 إشارة شراء: {data['symbol']} بسعر {data['current_price']} ج.م
"
            f"📥 الدفعة الأولى: 20% من السيولة (صالحة {STRATEGY_CONFIG['execution_window_min']} دقيقة)
"
            f"❄️ التبريد 1: عند {data['dip1_price']} ج.م ({int(STRATEGY_CONFIG['tranche_2_dip']*100)}%) • "
            f"التبريد 2: عند {data['dip2_price']} ج.م ({int(STRATEGY_CONFIG['tranche_3_dip']*100)}%)"
        )
        return banner_text

# ------------------------------------------------------------------------------
# 4. مرسل الإشعارات (Telegram Bot & Android Notifications)
# ------------------------------------------------------------------------------
def send_telegram_notification(bot_token: str, chat_id: str, text: str):
    """
    إرسال الإشعار فورياً لموبايل المستخدم عبر بوت تلجرام
    """
    if not bot_token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"خطأ إرسال التلجرام: {e}")

# ------------------------------------------------------------------------------
# 5. الواجهة الرئيسية وتشغيل السكربت (Kivy App Setup)
# ------------------------------------------------------------------------------
if __name__ == "__main__":
    print(f"=== تم تشغيل {APP_NAME} المخصص للبورصة المصرية ===")
    print(f"عدد الأصول المراقبة: {len(WATCHLIST)} أصلاً")
    
    # تجربة محاكاة فحص وإرسال إشارة لسهم LUTS
    engine = NoorAnalysisEngine(WATCHLIST)
    sample_analysis = engine.calculate_indicators(
        symbol="LUTS", 
        current_price=0.67, 
        rsi=54.0, 
        volume_ratio=3.2
    )
    
    if sample_analysis["is_valid"]:
        banner = engine.generate_push_banner_text(sample_analysis)
        print("
--- نموذج الإشعار المعتمد لشاشة القفل ---")
        print(banner)
