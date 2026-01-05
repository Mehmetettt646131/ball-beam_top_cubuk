import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button

# FİZİKSEL PARAMETRELER

yercekimi = 9.81
dt = 0.02
top_yaricap = 0.05
cubuk_yarim_uzunluk = 1.0

# VERİ KAYDI İÇİN LİSTELER 

veri_zaman = []
veri_konum = []
veri_aci = []


# DURUM DEĞİŞKENLERİ

top_konum = 0.2
top_hiz = 0.0
cubuk_aci_gercek = 0.0
cubuk_aci_dinamik = 0.0
cubuk_aci_gorsel = 0.0
zaman = 0.0

# GÜRÜLTÜ AYARLARI

olcum_gurultusu_acik = False
fiziksel_gurultu_acik = False
cubuk_darbesi = 0.0


# SEZGİSEL  KONTROL 

def ucgen_uyelik(x, sol, tepe, sag):
    return np.maximum(0, np.minimum((x - sol) / (tepe - sol), (sag - x) / (sag - tepe)))

def sezgisel_denetleyici(mevcut_konum, mevcut_hiz):
    # 1. BULANIKLAŞTIRMA 
    # Konum Üyelikleri
    u_konum_NB = ucgen_uyelik(mevcut_konum, -1.6, -1.0, -0.4) 
    u_konum_NS = ucgen_uyelik(mevcut_konum, -1.0, -0.5,  0.0) 
    u_konum_Z  = ucgen_uyelik(mevcut_konum, -0.3,  0.0,  0.3) 
    u_konum_PS = ucgen_uyelik(mevcut_konum,  0.0,  0.5,  1.0) 
    u_konum_PB = ucgen_uyelik(mevcut_konum,  0.4,  1.0,  1.6) 

    # Hız Üyelikleri
    u_hiz_NB = ucgen_uyelik(mevcut_hiz, -2.0, -1.0, -0.1) 
    u_hiz_NS = ucgen_uyelik(mevcut_hiz, -1.0, -0.3,  0.0) 
    u_hiz_Z  = ucgen_uyelik(mevcut_hiz, -0.2,  0.0,  0.2) 
    u_hiz_PS = ucgen_uyelik(mevcut_hiz,  0.0,  0.3,  1.0) 
    u_hiz_PB = ucgen_uyelik(mevcut_hiz,  0.1,  1.0,  2.0) 

    # 2. KURALLAR 
    aktif_kurallar = []
    
    # Temel Dengeleme
    aktif_kurallar.append((u_konum_NB, 0.45))
    aktif_kurallar.append((u_konum_NS, 0.25))
    aktif_kurallar.append((u_konum_PS, -0.25))
    aktif_kurallar.append((u_konum_PB, -0.45))
    
    # Stabilite
    aktif_kurallar.append((np.minimum(u_konum_Z, u_hiz_Z), 0.0))
    
    # Frenleme (Önleyici Kontrol)
    aktif_kurallar.append((np.minimum(u_konum_Z, u_hiz_NB), 0.18)) 
    aktif_kurallar.append((np.minimum(u_konum_Z, u_hiz_PB), -0.18)) 
    
    # Çapraz durum (Top solda ama sağa gidiyor)
    aktif_kurallar.append((np.minimum(u_konum_NB, u_hiz_PB), 0.1)) 

    # 3. DURULAMA 
    toplam_agirlik_deger = 0.0
    toplam_agirlik = 0.0
    
    for guc, aci in aktif_kurallar:
        toplam_agirlik_deger += guc * aci
        toplam_agirlik += guc
        
    if toplam_agirlik == 0: return 0.0
    
    cikti = toplam_agirlik_deger / toplam_agirlik
    return np.clip(cikti, -0.5, 0.5)

# SİMÜLASYON ADIMLARI

def adim():
    global top_konum, top_hiz, cubuk_aci_gercek, cubuk_aci_dinamik, cubuk_aci_gorsel, zaman, cubuk_darbesi
    
    # Veri Kaydı (Grafik çizmek için hafızaya atıyoruz)
    veri_zaman.append(zaman)
    veri_konum.append(top_konum)
    veri_aci.append(cubuk_aci_gercek)
    
    okunan_konum = top_konum
    okunan_hiz = top_hiz
    
    if olcum_gurultusu_acik:
        okunan_konum += np.random.normal(0, 0.03)
        okunan_hiz += np.random.normal(0, 0.1)
        
    istenen_aci = sezgisel_denetleyici(okunan_konum, okunan_hiz)
    
    zaman_sabiti = 0.1
    cubuk_aci_gercek += (istenen_aci - cubuk_aci_gercek) * dt / zaman_sabiti
    
    bozucu_etki = 0.0
    if fiziksel_gurultu_acik:
        bozucu_etki = (0.02 * np.sin(0.001 * zaman) + 0.01 * np.random.randn())
        
    cubuk_darbesi *= 0.95
    cubuk_aci_dinamik = cubuk_aci_gorsel
    cubuk_aci_gorsel = cubuk_aci_gercek + bozucu_etki + cubuk_darbesi
    
    ivme = (5.0 / 7.0) * yercekimi * np.sin(cubuk_aci_dinamik)
    top_hiz += ivme * dt
    top_konum += top_hiz * dt
    
    top_konum = np.clip(top_konum, -cubuk_yarim_uzunluk, cubuk_yarim_uzunluk)
    zaman += dt

# GÖRSELLEŞTİRME

fig, ax = plt.subplots()
plt.subplots_adjust(bottom=0.32)
ax.set_xlim(-1.2, 1.2)
ax.set_ylim(-0.6, 0.6)
ax.set_aspect('equal')

cubuk_cizgi, = ax.plot([], [], lw=4)
top_nokta, = ax.plot([], [], 'o', markersize=14)
bilgi_yazisi = ax.text(-1.15, 0.45, "", fontsize=9)

def guncelle(frame):
    adim()
    x1 = -cubuk_yarim_uzunluk * np.cos(cubuk_aci_gorsel)
    y1 = -cubuk_yarim_uzunluk * np.sin(cubuk_aci_gorsel)
    x2 = cubuk_yarim_uzunluk * np.cos(cubuk_aci_gorsel)
    y2 = cubuk_yarim_uzunluk * np.sin(cubuk_aci_gorsel)
    cubuk_cizgi.set_data([x1, x2], [y1, y2])
    
    top_x = top_konum * np.cos(cubuk_aci_gorsel)
    top_y = top_konum * np.sin(cubuk_aci_gorsel)
    normal_x = -np.sin(cubuk_aci_gorsel)
    normal_y = np.cos(cubuk_aci_gorsel)
    top_nokta.set_data([top_x + top_yaricap * normal_x], [top_y + top_yaricap * normal_y])
    
    # EKRAN YAZISINI BURADA GÜNCELLİYORUZ
    bilgi_yazisi.set_text(
        f"Mod: SEZGİSEL (Manuel)\n"
        f"Zaman: {zaman:.2f}s\n"
        f"Ölçüm Gürültüsü: {olcum_gurultusu_acik}\n"
        f"Fiziksel Gürültü: {fiziksel_gurultu_acik}"
    )
    return cubuk_cizgi, top_nokta, bilgi_yazisi

# Grafik
def grafik_ciz(event):
    plt.figure(figsize=(10, 4))
    
    # Konum Grafiği
    plt.subplot(1, 2, 1)
    plt.plot(veri_zaman, veri_konum, 'b-', label='Top Konumu')
    plt.axhline(0, color='r', linestyle='--', label='Hedef (0)')
    plt.xlabel('Zaman (s)')
    plt.ylabel('Konum (m)')
    plt.title('Dengeleme Başarısı')
    plt.legend()
    plt.grid(True)
    
    # Açı Grafiği
    plt.subplot(1, 2, 2)
    plt.plot(veri_zaman, veri_aci, 'g-', label='Çubuk Açısı')
    plt.xlabel('Zaman (s)')
    plt.ylabel('Açı (Radyan)')
    plt.title('Kontrolcü Müdahalesi')
    plt.legend()
    plt.grid(True)
    
    plt.tight_layout()
    plt.show()

# BUTONLAR

def btn_darbe_bas(event): global cubuk_darbesi; cubuk_darbesi = 1.0
def btn_olcum_degis(event): global olcum_gurultusu_acik; olcum_gurultusu_acik = not olcum_gurultusu_acik
def btn_fizik_degis(event): global fiziksel_gurultu_acik; fiziksel_gurultu_acik = not fiziksel_gurultu_acik
def btn_sifirla(event):
    global top_konum, top_hiz, cubuk_aci_gercek, cubuk_aci_dinamik, cubuk_aci_gorsel, zaman, cubuk_darbesi, veri_zaman, veri_konum, veri_aci
    top_konum, top_hiz, cubuk_aci_gercek, cubuk_aci_dinamik, cubuk_aci_gorsel, cubuk_darbesi, zaman = 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    veri_zaman = [] # Verileri de sıfırla ki grafik temizlensin
    veri_konum = []
    veri_aci = []

ax_darbe = plt.axes([0.05, 0.12, 0.15, 0.08])
ax_olcum = plt.axes([0.25, 0.12, 0.15, 0.08])
ax_fizik = plt.axes([0.45, 0.12, 0.15, 0.08])
ax_reset = plt.axes([0.65, 0.12, 0.12, 0.08])
ax_grafik = plt.axes([0.80, 0.12, 0.15, 0.08]) # Grafik Butonu

btn1 = Button(ax_darbe, "Darbe")
btn2 = Button(ax_olcum, "Ölçüm G.")
btn3 = Button(ax_fizik, "Fiziksel G.")
btn4 = Button(ax_reset, "Sıfırla")
btn5 = Button(ax_grafik, "GRAFİK ÇİZ", color='orange')

btn1.on_clicked(btn_darbe_bas)
btn2.on_clicked(btn_olcum_degis)
btn3.on_clicked(btn_fizik_degis)
btn4.on_clicked(btn_sifirla)
btn5.on_clicked(grafik_ciz)

animasyon = FuncAnimation(fig, guncelle, interval=20)
plt.show()