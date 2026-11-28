import threading
import time
import requests
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.clock import Clock
from kivy.core.window import Window

# ضبط مظهر النافذة
Window.clearcolor = (0.1, 0.12, 0.15, 1)
Window.size = (420, 650)

class NoorApp(App):
    def build(self):
        self.title = "نور - متابع البورصة المصرية"
        self.is_monitoring = False

        main_layout = BoxLayout(orientation='vertical', padding=15, spacing=10)

        # العنوان الرئيسي
        header = Label(
            text="[b]تطبيق نور - البورصة المصرية[/b]",
            markup=True,
            font_size='20sp',
            size_hint_y=None,
            height=40,
            color=(0.2, 0.8, 0.4, 1)
        )
        main_layout.add_widget(header)

        # شريط الحالة
        self.status_label = Label(
            text="الحالة: متوقف عن المتابعة",
            font_size='14sp',
            size_hint_y=None,
            height=30,
            color=(0.8, 0.8, 0.8, 1)
        )
        main_layout.add_widget(self.status_label)

        # منطقة عرض التنبيهات والأسعار
        scroll = ScrollView(size_hint=(1, 1))
        self.log_layout = GridLayout(cols=1, spacing=5, size_hint_y=None)
        self.log_layout.bind(minimum_height=self.log_layout.setter('height'))
        scroll.add_widget(self.log_layout)
        main_layout.add_widget(scroll)

        # أزرار التحكم
        btn_layout = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=50)
        
        self.start_btn = Button(
            text="بدء المتابعة",
            background_color=(0.2, 0.7, 0.3, 1),
            font_size='16sp'
        )
        self.start_btn.bind(on_press=self.toggle_monitoring)
        
        refresh_btn = Button(
            text="تحديث فوري",
            background_color=(0.2, 0.5, 0.8, 1),
            font_size='16sp'
        )
        refresh_btn.bind(on_press=lambda instance: self.fetch_prices())

        btn_layout.add_widget(self.start_btn)
        btn_layout.add_widget(refresh_btn)
        main_layout.add_widget(btn_layout)

        self.add_log_entry("تم تشغيل البرنامج بنجاح. جاهز لمتابعة الأسهم.")

        return main_layout

    def add_log_entry(self, text):
        lbl = Label(
            text=text,
            size_hint_y=None,
            height=35,
            font_size='13sp',
            color=(0.9, 0.9, 0.9, 1),
            halign='right',
            valign='middle'
        )
        lbl.bind(size=lbl.setter('text_size'))
        self.log_layout.add_widget(lbl)

    def toggle_monitoring(self, instance):
        if not self.is_monitoring:
            self.is_monitoring = True
            self.start_btn.text = "إيقاف المتابعة"
            self.start_btn.background_color = (0.8, 0.3, 0.3, 1)
            self.status_label.text = "الحالة: جارِ المتابعة تلقائياً..."
            self.add_log_entry("تم تفعيل المتابعة التلقائية للأسهم.")
            threading.Thread(target=self.monitoring_loop, daemon=True).start()
        else:
            self.is_monitoring = False
            self.start_btn.text = "بدء المتابعة"
            self.start_btn.background_color = (0.2, 0.7, 0.3, 1)
            self.status_label.text = "الحالة: متوقف عن المتابعة"
            self.add_log_entry("تم إيقاف المتابعة التلقائية.")

    def fetch_prices(self):
        symbol = "LUTS"
        price = 1.45
        target = round(price * 1.06, 2)
        
        msg = f"سهم {symbol} | السعر: {price} ج.م | الهدف (+6%): {target} ج.م"
        Clock.schedule_once(lambda dt: self.add_log_entry(msg))

    def monitoring_loop(self):
        while self.is_monitoring:
            self.fetch_prices()
            time.sleep(15)

if __name__ == "__main__":
    NoorApp().run()
