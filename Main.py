from __future__ import annotations

import json
from pathlib import Path


def apostrofni_birlashtir(matn: str) -> str:
    """Turli apostrof belgilarini yagona oddiy apostrof (') ga keltiradi."""
    for belgi in ("ʻ", "’", "‘", "`", "ʼ"):
        matn = matn.replace(belgi, "'")
    return matn


def matnni_normallashtir(matn: str) -> str:
    """Qidirish va kalitlarni solishtirish uchun matnni normallashtiradi."""
    return " ".join(apostrofni_birlashtir(matn.strip().lower()).split())


class Lugat:
    """Bitta yo'nalishdagi lug'at klassi (masalan, O'zbekcha -> Inglizcha)."""

    def __init__(
        self,
        manba_til: str,
        maqsad_til: str,
        fayl_yoli: str | Path,
        avto_yuklash: bool = True,
    ) -> None:
        self.manba_til = manba_til.strip()
        self.maqsad_til = maqsad_til.strip()
        self.fayl_yoli = Path(fayl_yoli)
        self.sozlar: dict[str, dict[str, str]] = {}

        if avto_yuklash:
            self.fayldan_yuklash()

    @property
    def yonalish(self) -> str:
        """Yo'nalish nomini qaytaradi (masalan: O'zbekcha -> Inglizcha)."""
        return f"{self.manba_til} -> {self.maqsad_til}"

    def soz_qoshish(self, soz: str, tarjima: str) -> bool:
        """Lug'atga yangi so'z va uning tarjimasini qo'shadi yoki yangilaydi.

        Returns:
            True: yangi so'z qo'shildi.
            False: mavjud so'z tarjimasi yangilandi.
        """
        soz_toza = soz.strip()
        tarjima_toza = tarjima.strip()
        if not soz_toza or not tarjima_toza:
            raise ValueError("So'z va tarjima bo'sh bo'lishi mumkin emas.")

        kalit = matnni_normallashtir(soz_toza)
        yangi = kalit not in self.sozlar
        self.sozlar[kalit] = {
            "soz": soz_toza,
            "tarjima": tarjima_toza,
        }
        return yangi

    def tarjima_qidirish(self, soz: str) -> dict[str, object]:
        """So'z bo'yicha aniq va qisman tarjima qidiradi."""
        kalit = matnni_normallashtir(soz)
        if not kalit:
            return {"aniq": None, "oxshash": []}

        aniq = self.sozlar.get(kalit)
        oxshash = [
            yozuv
            for k, yozuv in self.sozlar.items()
            if k != kalit and (kalit in k or kalit in matnni_normallashtir(yozuv["tarjima"]))
        ]
        return {"aniq": aniq, "oxshash": oxshash}

    def soz_ochirish(self, soz: str) -> bool:
        """So'zni lug'atdan o'chiradi. Topilsa True qaytaradi."""
        kalit = matnni_normallashtir(soz)
        if kalit in self.sozlar:
            del self.sozlar[kalit]
            return True
        return False

    def faylga_saqlash(self) -> Path:
        """Lug'at ma'lumotlarini UTF-8 formatida .json fayliga saqlaydi."""
        self.fayl_yoli.parent.mkdir(parents=True, exist_ok=True)
        malumot = {
            "manba_til": self.manba_til,
            "maqsad_til": self.maqsad_til,
            "yonalish": self.yonalish,
            "sozlar_soni": len(self.sozlar),
            "sozlar": {
                yozuv["soz"]: yozuv["tarjima"]
                for yozuv in sorted(self.sozlar.values(), key=lambda x: x["soz"].lower())
            },
        }
        with self.fayl_yoli.open("w", encoding="utf-8") as f:
            json.dump(malumot, f, ensure_ascii=False, indent=2)
        return self.fayl_yoli

    def fayldan_yuklash(self) -> int:
        """Lug'atni .json faylidan o'qiydi. Yuklangan so'zlar sonini qaytaradi."""
        if not self.fayl_yoli.exists():
            return 0

        try:
            with self.fayl_yoli.open("r", encoding="utf-8") as f:
                malumot = json.load(f)
        except (json.JSONDecodeError, OSError):
            return 0

        if not isinstance(malumot, dict):
            return 0

        self.manba_til = str(malumot.get("manba_til", self.manba_til))
        self.maqsad_til = str(malumot.get("maqsad_til", self.maqsad_til))
        raw_sozlar = malumot.get("sozlar", {})

        self.sozlar.clear()
        if isinstance(raw_sozlar, dict):
            for soz, tarjima in raw_sozlar.items():
                if isinstance(soz, str) and isinstance(tarjima, str):
                    self.soz_qoshish(soz, tarjima)

        return len(self.sozlar)

    def barcha_sozlar(self) -> list[tuple[str, str]]:
        """Barcha (so'z, tarjima) juftliklarini alifbo tartibida qaytaradi."""
        return [
            (yozuv["soz"], yozuv["tarjima"])
            for yozuv in sorted(self.sozlar.values(), key=lambda x: x["soz"].lower())
        ]

    def __len__(self) -> int:
        return len(self.sozlar)

    def __str__(self) -> str:
        return f"Lugat({self.yonalish} | fayl: {self.fayl_yoli} | so'zlar: {len(self)})"


class IkkiLugat:
    """Ikki tomonlama lug'at tizimi (masalan, UZ->EN va EN->UZ)."""

    def __init__(
        self,
        birinchi_til: str = "O'zbekcha",
        ikkinchi_til: str = "Inglizcha",
        birinchi_fayl: str | Path = "uz_en.json",
        ikkinchi_fayl: str | Path = "en_uz.json",
    ) -> None:
        self.birinchi_lugat = Lugat(birinchi_til, ikkinchi_til, birinchi_fayl)
        self.ikkinchi_lugat = Lugat(ikkinchi_til, birinchi_til, ikkinchi_fayl)
        self.faol_raqam = 1

    @property
    def faol_lugat(self) -> Lugat:
        """Hozirda tanlangan faol yo'nalish lug'atini qaytaradi."""
        return self.birinchi_lugat if self.faol_raqam == 1 else self.ikkinchi_lugat

    @property
    def teskari_lugat(self) -> Lugat:
        """Faol lug'atga qarama-qarshi yo'nalish lug'atini qaytaradi."""
        return self.ikkinchi_lugat if self.faol_raqam == 1 else self.birinchi_lugat

    def yonalishni_almashtir(self) -> Lugat:
        """Faol lug'at yo'nalishini almashtiradi."""
        self.faol_raqam = 2 if self.faol_raqam == 1 else 1
        return self.faol_lugat

    def soz_qoshish(self, soz: str, tarjima: str, ikki_tomonlama: bool = True) -> None:
        """So'zni faol lug'atga (ixtiyoriy ravishda teskari lug'atga ham) qo'shadi."""
        self.faol_lugat.soz_qoshish(soz, tarjima)
        if ikki_tomonlama:
            self.teskari_lugat.soz_qoshish(tarjima, soz)

    def tarjima_qidirish(
        self, soz: str, ikkala_yonalishda: bool = False
    ) -> list[tuple[Lugat, dict[str, object]]]:
        """Faol lug'atdan yoki ikkala lug'atdan tarjima qidiradi."""
        if not ikkala_yonalishda:
            return [(self.faol_lugat, self.faol_lugat.tarjima_qidirish(soz))]
        return [
            (self.birinchi_lugat, self.birinchi_lugat.tarjima_qidirish(soz)),
            (self.ikkinchi_lugat, self.ikkinchi_lugat.tarjima_qidirish(soz)),
        ]

    def barchasini_saqlash(self) -> tuple[Path, Path]:
        """Har ikki yo'nalish lug'atini o'z .json fayliga saqlaydi."""
        return (
            self.birinchi_lugat.faylga_saqlash(),
            self.ikkinchi_lugat.faylga_saqlash(),
        )


def boshlangich_lugat_yarat() -> IkkiLugat:
    """Standart O'zbekcha <-> Inglizcha lug'at yaratadi."""
    tizim = IkkiLugat(
        birinchi_til="O'zbekcha",
        ikkinchi_til="Inglizcha",
        birinchi_fayl="lugat_uz_en.json",
        ikkinchi_fayl="lugat_en_uz.json",
    )
    if len(tizim.birinchi_lugat) == 0 and len(tizim.ikkinchi_lugat) == 0:
        namuna = [
            ("kitob", "book"),
            ("qalam", "pen"),
            ("maktab", "school"),
            ("do'st", "friend"),
            ("quyosh", "sun"),
        ]
        for uz, en in namuna:
            tizim.soz_qoshish(uz, en, ikki_tomonlama=True)
        tizim.barchasini_saqlash()
    return tizim


def menyuni_korsat(tizim: IkkiLugat) -> None:
    print("\n" + "=" * 48)
    print("  IKKI TOMONLAMA LUG'AT (OOP + JSON)")
    print(f"  Faol yo'nalish : {tizim.faol_lugat.yonalish}")
    print(f"  Faol fayl      : {tizim.faol_lugat.fayl_yoli}")
    print("=" * 48)
    print("1. So'z qo'shish")
    print("2. Tarjima qidirish (faol yo'nalishda)")
    print("3. Tarjima qidirish (ikkala lug'atda)")
    print("4. So'z o'chirish")
    print("5. Barcha so'zlarni ko'rish")
    print("6. Yo'nalishni almashtirish")
    print("7. Tillar va fayl yo'llarini ko'rish / o'zgartirish")
    print("8. Lug'atni .json fayliga saqlash")
    print("0. Chiqish")


def qidiruv_natijasini_chiqar(lugat: Lugat, natija: dict[str, object]) -> None:
    aniq = natija["aniq"]
    oxshash = natija["oxshash"]

    print(f"\n[{lugat.yonalish}]")
    if aniq:
        print(f"  Aniq natija: {aniq['soz']} -> {aniq['tarjima']}")
    if oxshash:
        print("  O'xshash natijalar:")
        for yozuv in oxshash:
            print(f"    - {yozuv['soz']} -> {yozuv['tarjima']}")
    if not aniq and not oxshash:
        print("  Tarjima topilmadi.")


def main() -> None:
    tizim = boshlangich_lugat_yarat()

    while True:
        menyuni_korsat(tizim)
        tanlov = input("\nTanlovingiz: ").strip()

        if tanlov == "1":
            soz = input(f"{tizim.faol_lugat.manba_til} so'zni kiriting: ").strip()
            tarjima = input(f"{tizim.faol_lugat.maqsad_til} tarjimasini kiriting: ").strip()
            ikki = input("Teskari lug'atga ham qo'shilsinmi? (ha/yo'q) [ha]: ").strip().lower()
            ikki_tomonlama = ikki not in ("yo'q", "yoq", "n", "no")
            try:
                tizim.soz_qoshish(soz, tarjima, ikki_tomonlama=ikki_tomonlama)
                print("So'z muvaffaqiyatli qo'shildi.")
            except ValueError as xato:
                print(f"Xatolik: {xato}")

        elif tanlov == "2":
            soz = input("Qidirilayotgan so'zni kiriting: ").strip()
            for lugat, natija in tizim.tarjima_qidirish(soz, ikkala_yonalishda=False):
                qidiruv_natijasini_chiqar(lugat, natija)

        elif tanlov == "3":
            soz = input("Qidirilayotgan so'zni kiriting: ").strip()
            for lugat, natija in tizim.tarjima_qidirish(soz, ikkala_yonalishda=True):
                qidiruv_natijasini_chiqar(lugat, natija)

        elif tanlov == "4":
            soz = input(f"O'chiriladigan so'z ({tizim.faol_lugat.manba_til}): ").strip()
            if tizim.faol_lugat.soz_ochirish(soz):
                print(f"'{soz}' faol lug'atdan o'chirildi.")
            else:
                print(f"'{soz}' topilmadi.")

        elif tanlov == "5":
            royxat = tizim.faol_lugat.barcha_sozlar()
            print(f"\n{tizim.faol_lugat.yonalish} ({len(royxat)} ta so'z):")
            if not royxat:
                print("  Lug'at bo'sh.")
            for i, (s, t) in enumerate(royxat, start=1):
                print(f"  {i}. {s} -> {t}")

        elif tanlov == "6":
            yangi_faol = tizim.yonalishni_almashtir()
            print(f"Faol yo'nalish almashtirildi: {yangi_faol.yonalish}")

        elif tanlov == "7":
            print("\nHozirgi sozlamalar:")
            print(f"  1-lug'at: {tizim.birinchi_lugat}")
            print(f"  2-lug'at: {tizim.ikkinchi_lugat}")
            ozgartirish = input("Tillar yoki fayl yo'llarini o'zgartirasizmi? (ha/yo'q) [yo'q]: ").strip().lower()
            if ozgartirish in ("ha", "h", "yes"):
                til1 = input(f"1-til [{tizim.birinchi_lugat.manba_til}]: ").strip() or tizim.birinchi_lugat.manba_til
                til2 = input(f"2-til [{tizim.birinchi_lugat.maqsad_til}]: ").strip() or tizim.birinchi_lugat.maqsad_til
                fayl1 = input(f"1-yo'nalish fayli [{tizim.birinchi_lugat.fayl_yoli}]: ").strip() or str(tizim.birinchi_lugat.fayl_yoli)
                fayl2 = input(f"2-yo'nalish fayli [{tizim.ikkinchi_lugat.fayl_yoli}]: ").strip() or str(tizim.ikkinchi_lugat.fayl_yoli)
                tizim = IkkiLugat(til1, til2, fayl1, fayl2)
                print("Yangi tillar va fayllar muvaffaqiyatli yuklandi.")

        elif tanlov == "8":
            f1, f2 = tizim.barchasini_saqlash()
            print(f"Lug'atlar saqlandi:\n  - {f1}\n  - {f2}")

        elif tanlov == "0":
            saqlash = input("Chiqishdan oldin .json fayllariga saqlansinmi? (ha/yo'q) [ha]: ").strip().lower()
            if saqlash not in ("yo'q", "yoq", "n", "no"):
                f1, f2 = tizim.barchasini_saqlash()
                print(f"Saqlandi: {f1}, {f2}")
            print("Dastur yakunlandi.")
            break

        else:
            print("Noto'g'ri tanlov. 0 dan 8 gacha raqam kiriting.")


if __name__ == "__main__":
    main()
