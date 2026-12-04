import type { Metadata } from "next";
import { LegalDocument, type LegalContent } from "@/components/LegalDocument";

export const metadata: Metadata = {
  title: "Kullanım Koşulları",
  description:
    "ButikAI web sitesi kullanım koşulları, geliştirme aşamasındaki ürün ve simülasyon bilgilendirmesi.",
};

const tr: LegalContent = {
  title: "Kullanım Koşulları",
  intro:
    "Bu web sitesini ziyaret ederek aşağıdaki kullanım koşullarını kabul etmiş olursunuz. ButikAI, Türkiye merkezli bağımsız bir yazılım girişimidir.",
  sections: [
    {
      heading: "1. Hizmet Kapsamı ve Geliştirme Durumu",
      paragraphs: [
        "Bu web sitesi ButikAI'nin faaliyet alanlarını, aktif hizmetlerini ve geliştirme aşamasındaki ürünlerini (AI Şirket OS dahil) tanıtmak amacıyla hazırlanmıştır.",
        "'Geliştirme Aşamasında' veya 'Yakında' etiketi taşıyan ürün ve entegrasyonlar henüz genel kullanıma açık değildir. AI Şirket OS sayfasındaki panel ve mesajlaşma ekranı yalnızca bir tasarım simülasyonudur.",
      ],
    },
    {
      heading: "2. Kabul Edilebilir Kullanım",
      paragraphs: [
        "Web sitesini ve iletişim formunu yürürlükteki yasalara uygun şekilde kullanmayı kabul edersiniz.",
      ],
      bullets: [
        "İletişim formuna otomatik spam, zararlı kod veya yanıltıcı içerik göndermemek",
        "Web sitesinin altyapısına yetkisiz erişim veya hizmet dışı bırakma girişiminde bulunmamak",
      ],
    },
    {
      heading: "3. Fikri Mülkiyet",
      paragraphs: [
        "Bu sitedeki ButikAI marka adı, tasarım öğeleri, metinler ve kodlar aksi belirtilmedikçe ButikAI'ye aittir. İzin alınmadan ticari amaçla kopyalanamaz.",
      ],
    },
    {
      heading: "4. Sorumluluk Sınırı",
      paragraphs: [
        "Web sitesi 'olduğu gibi' sunulmaktadır. Bilgilendirme metinleri ve ürün planları önceden bildirim yapılmaksızın güncellenebilir. Herhangi bir özel proje veya yazılım geliştirme işi ayrıca yazılı mutabakat ile yürütülür.",
      ],
    },
    {
      heading: "5. Değişiklikler",
      paragraphs: [
        "Bu koşullar zaman zaman güncellenebilir. Güncel sürüm her zaman bu sayfada son güncelleme tarihiyle yayımlanır.",
      ],
    },
  ],
};

const en: LegalContent = {
  title: "Terms of Service",
  intro:
    "By accessing this website, you agree to the terms below. ButikAI is an independent software startup based in Türkiye.",
  sections: [
    {
      heading: "1. Scope and Development Status",
      paragraphs: [
        "This website presents ButikAI's areas of work, available services and products under development (including AI Company OS).",
        "Products and integrations labelled 'In Development' or 'Coming Soon' are not yet generally available. The dashboard and messaging screen on the AI Company OS page are a design simulation only.",
      ],
    },
    {
      heading: "2. Acceptable Use",
      paragraphs: [
        "You agree to use this website and its contact form in compliance with applicable law.",
      ],
      bullets: [
        "Do not send automated spam, malicious code or misleading content through the contact form",
        "Do not attempt unauthorised access to or disruption of the website infrastructure",
      ],
    },
    {
      heading: "3. Intellectual Property",
      paragraphs: [
        "Unless stated otherwise, the ButikAI name, design elements, copy and code on this site belong to ButikAI and may not be copied for commercial use without permission.",
      ],
    },
    {
      heading: "4. Disclaimer",
      paragraphs: [
        "This website is provided 'as is'. Product descriptions and roadmaps may change without prior notice. Any custom software or automation engagement is governed by a separate written agreement.",
      ],
    },
    {
      heading: "5. Updates",
      paragraphs: [
        "These terms may be updated from time to time. The latest version is always published on this page with its last-updated date.",
      ],
    },
  ],
};

export default function TermsOfServicePage() {
  return <LegalDocument tr={tr} en={en} />;
}
