import type { Metadata } from "next";
import { LegalDocument, type LegalContent } from "@/components/LegalDocument";

export const metadata: Metadata = {
  title: "Veri Silme Talimatları",
  description:
    "ButikAI ve Meta (WhatsApp / Instagram) uygulamaları kapsamında kullanıcı verilerinin silinmesi için başvuru talimatları.",
};

const tr: LegalContent = {
  title: "Veri Silme Talimatları",
  intro:
    "ButikAI web sitesi veya geliştirme aşamasındaki WhatsApp / Instagram entegrasyonlarımız kapsamında sizinle ilişkili olabilecek verilerin silinmesini talep edebilirsiniz. Bu sayfa Meta Developer uygulaması veri silme talimatları olarak da kullanılmaktadır.",
  sections: [
    {
      heading: "1. Hangi Veriler Silinebilir?",
      paragraphs: [
        "Şu anda bu web sitesinde kullanıcı hesabı bulunmamaktadır. Yalnızca iletişim formundan iletilen mesajlar (yapılandırıldığında) e-posta olarak alınır. Gelecekte WhatsApp Business Platform veya Instagram entegrasyonu bağlandığında, ilgili işletme hesabıyla paylaşılan mesaj ve iletişim kayıtları da silme kapsamına girer.",
      ],
    },
    {
      heading: "2. Veri Silme Talebi Nasıl Gönderilir?",
      paragraphs: [
        "Verilerinizin silinmesi için aşağıdaki iletişim e-postasına veya İletişim (/contact) sayfasına 'Veri Silme Talebi' başlığıyla yazabilirsiniz. Talebinizde şunları belirtmeniz yeterlidir:",
      ],
      bullets: [
        "İletişim formunu kullandıysanız: mesajı gönderdiğiniz e-posta adresi",
        "Gelecekteki WhatsApp / Instagram entegrasyonları için: ilgili telefon numarası veya Instagram kullanıcı adı ve etkileşimde bulunduğunuz işletme adı",
      ],
    },
    {
      heading: "3. İşlem Süreci",
      paragraphs: [
        "Talebiniz alındığında kimlik/hesap eşleştirmesi yapılır ve kayıtlı verileriniz makul süre içinde silinerek e-posta ile bilgilendirme yapılır. Yasal yükümlülük gerektirmeyen tüm kayıtlar kaldırılır.",
      ],
    },
  ],
};

const en: LegalContent = {
  title: "Data Deletion Instructions",
  intro:
    "You can request the deletion of any personal data associated with you from the ButikAI website or our WhatsApp / Instagram integrations under development. This page also serves as our Meta Developer Data Deletion Instructions URL.",
  sections: [
    {
      heading: "1. What Data Can Be Deleted?",
      paragraphs: [
        "This website does not have user accounts. Currently, only messages submitted through the contact form (when e-mail delivery is configured) are received by e-mail. Once WhatsApp Business Platform or Instagram integrations are launched, message and contact records linked to a connected business account can also be deleted upon request.",
      ],
    },
    {
      heading: "2. How to Submit a Deletion Request",
      paragraphs: [
        "Send a request with the subject 'Data Deletion Request' to the contact e-mail below or via our Contact (/contact) page, including:",
      ],
      bullets: [
        "If you used the contact form: the e-mail address you submitted",
        "For future WhatsApp / Instagram integrations: the relevant phone number or Instagram username and the business account you contacted",
      ],
    },
    {
      heading: "3. Processing",
      paragraphs: [
        "After verifying the request, we delete matching records within a reasonable timeframe and confirm completion by e-mail.",
      ],
    },
  ],
};

export default function DataDeletionPage() {
  return <LegalDocument tr={tr} en={en} />;
}
