import ctypes
import sqlite3
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.scrollview import ScrollView
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDFillRoundFlatButton, MDFlatButton
from kivymd.uix.card import MDCard
from kivymd.uix.dialog import MDDialog
from kivymd.uix.label import MDLabel
from kivymd.uix.list import IconRightWidget, MDList, TwoLineRightIconListItem
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.textfield import MDTextField
from plyer import notification

# Windows bildirimlerinin engellenmesini kaldıran sihirli satır
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        "butcer.budget.app.1"
    )
except:
    pass

Window.size = (380, 680)


def db_kur():
    conn = sqlite3.connect("butce.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS abonelikler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            isim TEXT NOT NULL,
            fiyat REAL NOT NULL,
            tarih TEXT
        )
    """)
    conn.commit()
    conn.close()


class SplashScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = MDBoxLayout(
            orientation="vertical",
            padding=dp(25),
            spacing=dp(20),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )

        card = MDCard(
            orientation="vertical",
            padding=dp(30),
            spacing=dp(20),
            size_hint=(0.95, None),
            height=dp(400),
            elevation=6,
            radius=[24, 24, 24, 24],
            md_bg_color=(0.10, 0.10, 0.14, 1),
            pos_hint={"center_x": 0.5},
        )

        logo_label = MDLabel(
            text="💎 BUTCER",
            font_style="H4",
            bold=True,
            halign="center",
            theme_text_color="Custom",
            text_color=(0.3, 0.85, 0.95, 1),
        )
        card.add_widget(logo_label)

        title_label = MDLabel(
            text="Akıllı Bütçe Yönetimi",
            font_style="H6",
            halign="center",
            theme_text_color="Custom",
            text_color=(0.9, 0.9, 0.9, 1),
        )
        sub_label = MDLabel(
            text=(
                "Aboneliklerini tek yerden yönet,\ngereksiz harcamalara anında"
                " son ver!"
            ),
            font_style="Body2",
            halign="center",
            theme_text_color="Hint",
        )

        btn_giris = MDFillRoundFlatButton(
            text="UYGULAMAYA BAŞLA",
            font_size="16sp",
            pos_hint={"center_x": 0.5},
            md_bg_color=(0.2, 0.6, 1, 1),
            text_color=(1, 1, 1, 1),
            on_release=self.reklam_ve_giris_yap,
        )

        card.add_widget(title_label)
        card.add_widget(sub_label)
        card.add_widget(btn_giris)
        layout.add_widget(card)
        self.add_widget(layout)

    def reklam_ve_giris_yap(self, instance):
        self.manager.current = "main_screen"


class MainScreen(MDScreen):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dialog = None

        main_layout = MDBoxLayout(
            orientation="vertical", padding=dp(15), spacing=dp(15)
        )

        header = MDCard(
            orientation="vertical",
            padding=dp(15),
            size_hint=(1, None),
            height=dp(85),
            md_bg_color=(0.14, 0.14, 0.2, 1),
            radius=[16, 16, 16, 16],
            elevation=2,
        )
        lbl_baslik = MDLabel(
            text="Aylık Toplam Gider",
            font_style="Caption",
            halign="center",
            theme_text_color="Hint",
        )
        self.lbl_toplam = MDLabel(
            text="0.00 TL",
            font_style="H5",
            bold=True,
            halign="center",
            theme_text_color="Custom",
            text_color=(0.3, 0.85, 0.95, 1),
        )
        header.add_widget(lbl_baslik)
        header.add_widget(self.lbl_toplam)
        main_layout.add_widget(header)

        input_card = MDCard(
            orientation="vertical",
            padding=dp(15),
            spacing=dp(12),
            size_hint=(1, None),
            height=dp(285),
            md_bg_color=(0.12, 0.12, 0.16, 1),
            radius=[16, 16, 16, 16],
            elevation=2,
        )
        self.txt_isim = MDTextField(
            hint_text="Abonelik Adı (Örn: Netflix)",
            mode="rectangle",
            line_color_focus=(0.3, 0.85, 0.95, 1),
        )
        self.txt_fiyat = MDTextField(
            hint_text="Aylık Ücret (TL)",
            mode="rectangle",
            input_filter="float",
            line_color_focus=(0.3, 0.85, 0.95, 1),
        )
        self.txt_tarih = MDTextField(
            hint_text="Ödeme Günü (Örn: 30)",
            mode="rectangle",
            line_color_focus=(0.3, 0.85, 0.95, 1),
        )

        btn_ekle = MDFillRoundFlatButton(
            text="+ ABONELİK EKLE",
            pos_hint={"center_x": 0.5},
            md_bg_color=(0.2, 0.7, 0.5, 1),
            on_release=self.abonelik_ekle,
        )

        input_card.add_widget(self.txt_isim)
        input_card.add_widget(self.txt_fiyat)
        input_card.add_widget(self.txt_tarih)
        input_card.add_widget(btn_ekle)
        main_layout.add_widget(input_card)

        scroll = ScrollView(size_hint=(1, 1))
        self.liste = MDList(spacing=dp(8))
        scroll.add_widget(self.liste)
        main_layout.add_widget(scroll)

        self.add_widget(main_layout)
        self.toplam_tutar = 0.0

    def on_enter(self):
        self.verileri_yukle()
        self.hatirlatici_kontrolu()

    def hatirlatici_kontrolu(self):
        try:
            conn = sqlite3.connect("butce.db")
            cursor = conn.cursor()
            cursor.execute("SELECT isim, fiyat, tarih FROM abonelikler")
            kayitlar = cursor.fetchall()
            conn.close()

            if kayitlar:
                # 1. Hem ekranın ortasında pop-up çıkaralım
                metin = "Aşağıdaki ödemelerin takip ediliyor:\n\n"
                for isim, fiyat, tarih in kayitlar:
                    metin += f"• {isim}: {fiyat} TL (Ödeme: {tarih})\n"
                self.uyari_goster("🔔 Ödeme Hatırlatıcısı", metin)

                # 2. Hem de sağ alttan Windows masaüstü bildirimi patlatalım
                notification.notify(
                    title="💎 Bütser Hatırlatıcı",
                    message=(
                        f"Aktif {len(kayitlar)} adet aboneliğin kontrol"
                        " ediliyor."
                    ),
                    timeout=5,
                )
        except Exception as e:
            print("Bildirim hatası:", e)

    def uyari_goster(self, baslik, mesaj):
        if not self.dialog:
            self.dialog = MDDialog(
                title=baslik,
                text=mesaj,
                buttons=[
                    MDFlatButton(
                        text="TAMAM",
                        text_color=(0.3, 0.85, 0.95, 1),
                        on_release=self.dialog_kapat,
                    )
                ],
            )
        else:
            self.dialog.title = baslik
            self.dialog.text = mesaj
        self.dialog.open()

    def dialog_kapat(self, instance):
        self.dialog.dismiss()

    def verileri_yukle(self):
        self.liste.clear_widgets()
        self.toplam_tutar = 0.0
        conn = sqlite3.connect("butce.db")
        cursor = conn.cursor()
        cursor.execute("SELECT id, isim, fiyat, tarih FROM abonelikler")
        kayitlar = cursor.fetchall()
        conn.close()

        for kayit in kayitlar:
            db_id, isim, fiyat, tarih = kayit
            self.toplam_tutar += fiyat
            self.liste_elemani_ekle(db_id, isim, fiyat, tarih)

        self.lbl_toplam.text = f"{self.toplam_tutar:.2f} TL"

    def liste_elemani_ekle(self, db_id, isim, fiyat, tarih):
        item = TwoLineRightIconListItem(
            text=f"{isim} - {fiyat:.2f} TL", secondary_text=f"Ödeme: {tarih}"
        )
        icon_del = IconRightWidget(
            icon="delete", on_release=lambda x: self.abonelik_sil(db_id, item)
        )
        item.add_widget(icon_del)
        self.liste.add_widget(item)

    def abonelik_ekle(self, instance):
        isim = self.txt_isim.text.strip()
        fiyat_str = self.txt_fiyat.text.strip()
        tarih = self.txt_tarih.text.strip() or "Belirtilmedi"

        if isim and fiyat_str:
            try:
                fiyat = float(fiyat_str)
            except ValueError:
                return

            conn = sqlite3.connect("butce.db")
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO abonelikler (isim, fiyat, tarih) VALUES (?, ?, ?)",
                (isim, fiyat, tarih),
            )
            db_id = cursor.lastrowid
            conn.commit()
            conn.close()

            self.toplam_tutar += fiyat
            self.lbl_toplam.text = f"{self.toplam_tutar:.2f} TL"
            self.liste_elemani_ekle(db_id, isim, fiyat, tarih)

            self.uyari_goster(
                "✅ Başarılı", f"{isim} ({fiyat} TL) başarıyla eklendi."
            )

            # Yeni ekleme yapınca da masaüstü bildirimi çakalım
            try:
                notification.notify(
                    title="✅ Yeni Abonelik",
                    message=f"{isim} listeye eklendi.",
                    timeout=4,
                )
            except:
                pass

            self.txt_isim.text = ""
            self.txt_fiyat.text = ""
            self.txt_tarih.text = ""

    def abonelik_sil(self, db_id, item_widget):
        conn = sqlite3.connect("butce.db")
        cursor = conn.cursor()
        cursor.execute("DELETE FROM abonelikler WHERE id = ?", (db_id,))
        conn.commit()
        conn.close()

        self.liste.remove_widget(item_widget)
        self.verileri_yukle()


class ButceApp(MDApp):

    def build(self):
        db_kur()
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Teal"

        sm = MDScreenManager()
        sm.add_widget(SplashScreen(name="splash_screen"))
        sm.add_widget(MainScreen(name="main_screen"))
        return sm


if __name__ == "__main__":
    ButceApp().run()