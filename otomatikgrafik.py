import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button
import random

# =========================================================
# FİZİKSEL PARAMETRELER
# =========================================================
yercekimi = 9.81
dt = 0.02
top_yaricap = 0.05
cubuk_yarim_uzunluk = 1.0

# =========================================================
# OTOMATİK TASARIM AYARLARI 
# =========================================================
POPULASYON_SAYISI = 30   # Biraz artırdım daha iyi sonuç bulsun
NESIL_LIMITI = 20        # Nesil sayısını artırdım
MUTASYON_SANSI = 0.1

EN_IYI_KATSAYILAR = [0.0, 0.0, 0.0, 0.0] 

# VERİ KAYDI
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

# =========================================================
# GENETİK ALGORİTMA FONKSİYONLARI
# =========================================================

def ucgen_hesapla(x, a, b, c):
    return np.maximum(0, np.minimum((x - a) / (b - a), (c - x) / (c - b)))

def performans_testi(aday_katsayilar):
    # Simülasyon başlangıç şartları
    sim_konum = 0.25 # Hafif sağdan başlatıyoruz
    sim_hiz = 0.0
    sim_aci = 0.0
    toplam_ceza = 0.0
    
    # 400 adım (8 saniye) test et
    for _ in range(400): 
        u_NB = ucgen_hesapla(sim_konum, -1.5, -1.0, -0.5)
        u_NS = ucgen_hesapla(sim_konum, -1.0, -0.5,  0.0)
        u_Z  = ucgen_hesapla(sim_konum, -0.3,  0.0,  0.3)
        u_PS = ucgen_hesapla(sim_konum,  0.0,  0.5,  1.0)
        u_PB = ucgen_hesapla(sim_konum,  0.5,  1.0,  1.5)
        
        # Aday katsayılar ile açı hesabı
        # [0]: NB (Sol) -> Pozitif Açı Vermeli
        # [1]: NS (Sol) -> Pozitif Açı Vermeli
        # [2]: PB (Sağ) -> Negatif Açı Vermeli
        # [3]: PS (Sağ) -> Negatif Açı Vermeli
        
        pay = (u_NB * aday_katsayilar[0]) + (u_NS * aday_katsayilar[1]) + (u_Z * 0.0) + (u_PS * aday_katsayilar[3]) + (u_PB * aday_katsayilar[2])
        payda = u_NB + u_NS + u_Z + u_PS + u_PB
        
        hedef_aci = 0.0
        if payda > 0:
            hedef_aci = pay / payda
            
        # KRİTİK DÜZELTME: Eğitim sırasında da frenleme (Damping) ekliyoruz
        # Top sağa gidiyorsa (+hız), açıyı azaltmalı (-etki)
        hedef_aci += sim_hiz * -0.15 
            
        sim_aci += (hedef_aci - sim_aci) * dt / 0.1
        ivme = (5.0/7.0) * yercekimi * np.sin(sim_aci)
        sim_hiz += ivme * dt
        sim_konum += sim_hiz * dt
        
        # Ceza Puanı: Merkeze uzaklık + Hızlı hareket cezası
        toplam_ceza += abs(sim_konum) + 0.1 * abs(sim_hiz)
        
        if abs(sim_konum) > cubuk_yarim_uzunluk:
            toplam_ceza += 5000 # Düşerse büyük ceza
            break
            
    return toplam_ceza

def optimizasyonu_baslat():
    print("-" * 40)
    print("REİZZZ Modu Aktif: Genetik Algoritma Başlıyor...")
    print("En iyi ayarlar aranıyor, lütfen bekle (20-30 sn)...")
    print("-" * 40)
    
    populasyon = []
    # Başlangıç popülasyonunu mantıklı aralıklarda oluşturuyoruz
    for _ in range(POPULASYON_SAYISI):
        birey = [
            random.uniform(0.3, 0.8),   # NB: Sol büyük hata -> Büyük pozitif açı
            random.uniform(0.1, 0.4),   # NS: Sol küçük hata -> Küçük pozitif açı
            random.uniform(-0.8, -0.3), # PB: Sağ büyük hata -> Büyük negatif açı
            random.uniform(-0.4, -0.1)  # PS: Sağ küçük hata -> Küçük negatif açı
        ]
        populasyon.append(birey)

    for nesil in range(NESIL_LIMITI):
        sonuclar = []
        for aday in populasyon:
            hata = performans_testi(aday)
            sonuclar.append((hata, aday))
        
        sonuclar.sort(key=lambda x: x[0])
        en_iyi_hata = sonuclar[0][0]
        print(f"Nesil {nesil+1}/{NESIL_LIMITI} | En Düşük Hata: {en_iyi_hata:.2f}")
        
        hayatta_kalanlar = sonuclar[:POPULASYON_SAYISI//2]
        yeni_populasyon = []
        
        # Elitizm: En iyiyi direkt yeni nesile aktar
        yeni_populasyon.append(sonuclar[0][1])
        
        while len(yeni_populasyon) < POPULASYON_SAYISI:
            e1 = random.choice(hayatta_kalanlar)[1]
            e2 = random.choice(hayatta_kalanlar)[1]
            kesim = random.randint(1, 3)
            cocuk = e1[:kesim] + e2[kesim:]
            
            # Mutasyon
            if random.random() < MUTASYON_SANSI:
                idx = random.randint(0, 3)
                degisim = random.uniform(-0.1, 0.1)
                cocuk[idx] += degisim
                
            yeni_populasyon.append(cocuk)
        populasyon = yeni_populasyon

    print("-" * 40)
    print("Optimizasyon Bitti! En iyi değerler bulundu.")
    print("-" * 40)
    return sonuclar[0][1]

# Algoritmayı çalıştır
EN_IYI_KATSAYILAR = optimizasyonu_baslat()

# =========================================================
# SİMÜLASYON VE KONTROLÖR
# =========================================================

def kontrolor(mevcut_konum, mevcut_hiz):
    w_NB = EN_IYI_KATSAYILAR[0]
    w_NS = EN_IYI_KATSAYILAR[1]
    w_PB = EN_IYI_KATSAYILAR[2]
    w_PS = EN_IYI_KATSAYILAR[3]

    k_NB = ucgen_hesapla(mevcut_konum, -1.5, -1.0, -0.5)
    k_NS = ucgen_hesapla(mevcut_konum, -1.0, -0.5,  0.0)
    k_Z  = ucgen_hesapla(mevcut_konum, -0.3,  0.0,  0.3)
    k_PS = ucgen_hesapla(mevcut_konum,  0.0,  0.5,  1.0)
    k_PB = ucgen_hesapla(mevcut_konum,  0.5,  1.0,  1.5)

    pay = (k_NB * w_NB) + (k_NS * w_NS) + (k_Z * 0.0) + (k_PS * w_PS) + (k_PB * w_PB)
    payda = k_NB + k_NS + k_Z + k_PS + k_PB
    
    istenen_aci = 0.0
    if payda > 0:
        istenen_aci = pay / payda
    
    # DÜZELTME BURADA: Hız desteği NEGATİF olmalı (Frenleme etkisi)
    # Eski kod: + 0.1 (Yanlış) -> Yeni kod: - 0.15 (Doğru)
    istenen_aci += mevcut_hiz * -0.15
    
    return np.clip(istenen_aci, -0.5, 0.5)

def adim():
    global top_konum, top_hiz, cubuk_aci_gercek, cubuk_aci_dinamik, cubuk_aci_gorsel, zaman, cubuk_darbesi
    
    # VERİ KAYDI
    veri_zaman.append(zaman)
    veri_konum.append(top_konum)
    veri_aci.append(cubuk_aci_gercek)
    
    olculen_konum = top_konum
    olculen_hiz = top_hiz
    
    if olcum_gurultusu_acik:
        olculen_konum += np.random.normal(0, 0.03)
        olculen_hiz += np.random.normal(0, 0.1)
        
    istenen_aci = kontrolor(olculen_konum, olculen_hiz)
    
    zaman_sabiti = 0.1
    cubuk_aci_gercek += (istenen_aci - cubuk_aci_gercek) * dt / zaman_sabiti
    
    fiziksel_gurultu = 0.0
    if fiziksel_gurultu_acik:
        fiziksel_gurultu = (0.02 * np.sin(0.001 * zaman) + 0.01 * np.random.randn())
        
    cubuk_darbesi *= 0.95
    cubuk_aci_dinamik = cubuk_aci_gorsel
    cubuk_aci_gorsel = cubuk_aci_gercek + fiziksel_gurultu + cubuk_darbesi
    
    top_ivme = (5.0 / 7.0) * yercekimi * np.sin(cubuk_aci_dinamik)
    top_hiz += top_ivme * dt
    top_konum += top_hiz * dt
    
    top_konum = np.clip(top_konum, -cubuk_yarim_uzunluk, cubuk_yarim_uzunluk)
    zaman += dt

# =========================================================
# GÖRSELLEŞTİRME
# =========================================================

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
    
    bilgi_yazisi.set_text(
        f"Mod: OTOMATİK (GA)\n"
        f"Zaman: {zaman:.2f}s\n"
        f"Ölçüm Gürültüsü: {olcum_gurultusu_acik}\n"
        f"Fiziksel Gürültü: {fiziksel_gurultu_acik}"
    )
    return cubuk_cizgi, top_nokta, bilgi_yazisi


# Grafik
def grafik_ciz(event):
    plt.figure(figsize=(10, 4))
    
    plt.subplot(1, 2, 1)
    plt.plot(veri_zaman, veri_konum, 'b-', label='Top Konumu')
    plt.axhline(0, color='r', linestyle='--', label='Hedef')
    plt.xlabel('Zaman (s)')
    plt.ylabel('Konum (m)')
    plt.title('GA Performansı')
    plt.legend()
    plt.grid(True)
    
    plt.subplot(1, 2, 2)
    plt.plot(veri_zaman, veri_aci, 'g-', label='Çubuk Açısı')
    plt.xlabel('Zaman (s)')
    plt.ylabel('Açı (Radyan)')
    plt.title('GA Kontrolcü Çıktısı')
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
    veri_zaman = []
    veri_konum = []
    veri_aci = []

ax_darbe = plt.axes([0.05, 0.12, 0.15, 0.08])
ax_olcum = plt.axes([0.25, 0.12, 0.15, 0.08])
ax_fizik = plt.axes([0.45, 0.12, 0.15, 0.08])
ax_reset = plt.axes([0.65, 0.12, 0.12, 0.08])
ax_grafik = plt.axes([0.80, 0.12, 0.15, 0.08])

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