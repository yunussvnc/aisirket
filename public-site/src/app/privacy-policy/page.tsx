import type { Metadata } from "next";
import { LegalDocument, type LegalContent } from "@/components/LegalDocument";

export const metadata: Metadata = {
  title: "Gizlilik Politikası",
  description:
    "ButikAI gizlilik politikası: web sitesi iletişim formu, planlanan WhatsApp ve Instagram entegrasyonları, veri işleme, saklama, silme ve kullanıcı hakları.",
};

const tr: LegalContent = {
  title: "Gizlilik Politikası",
  intro:
    "Bu Gizlilik Politikası, Türkiye merkezli bağımsız yazılım girişimi ButikAI tarafından işletilen bu web sitesinde şu anda hangi verilerin işlendiğini ve geliştirme aşamasındaki WhatsApp ile Instagram entegrasyonlarında verilerin nasıl işlenebileceğini şeffaf biçimde açıklar.",
  sections: [
    {
      heading: "1. Bu Web Sitesinde Şu An İşlenen Veriler",
      paragraphs: [
        "Bu web sitesi bir tanıtım sitesidir. Hesap oluşturma, ödeme veya takip çerezi içermez. Dil tercihiniz (TR/EN) yalnızca kendi tarayıcınızın yerel depolama alanında (localStorage) tutulur ve sunucumuza gönderilmez.",
        "İletişim formunu doldurup gönderdiğinizde; adınız, e-posta adresiniz, isteğe bağlı işletme adınız, konu ve mesaj içeriğiniz yalnızca size dönüş yapılabilmesi amacıyla sunucu üzerinden e-posta olarak iletilir. İletişim formu altyapısı yapılandırılmamışsa mesajınız gönderilmez ve saklanmaz.",
      ],
    },
    {
      heading: "2. Instagram ve WhatsApp Entegrasyonlarının Amacı",
      paragraphs: [
        "ButikAI, işletmelerin müşteri mesajlarını yanıtlamasına, talepleri sınıflandırmasına ve randevu/CRM süreçlerini yönetmesine yardımcı olmak amacıyla Meta'nın resmi WhatsApp Business Platform ve Instagram Messaging API'leri üzerinde entegrasyonlar geliştirmektedir.",
        "Bu entegrasyonlar şu anda geliştirme aşamasındadır. Devreye alındığında yalnızca işletme hesabı sahibinin açık yetkilendirmesi (OAuth / Meta izin akışı) ile bağlanacaktır.",
      ],
    },
    {
      heading: "3. Entegrasyonlar Kapsamında İşlenebilecek Veriler",
      paragraphs: [
        "Geliştirme tamamlanıp bir işletme hesabı bağlandığında, yalnızca ilgili işletmenin yetkilendirdiği kapsamda şu veriler işlenebilir:",
      ],
      bullets: [
        "İşletme hesabına gönderilen WhatsApp veya Instagram DM mesaj içerikleri ve zaman damgaları",
        "Meta API'leri tarafından iletilen gönderici tanımlayıcıları (örneğin kullanıcı adı veya platform kimliği)",
        "Müşteri talebine yanıt üretmek veya randevu/destek kaydı açmak için gerekli işlem verileri",
      ],
    },
    {
      heading: "4. Verilerin Saklanması ve Silinmesi",
      paragraphs: [
        "İletişim formu üzerinden iletilen e-postalar, talebiniz sonuçlanana ve makul bir iletişim süresi boyunca e-posta gelen kutumuzda tutulur; talep etmeniz hâlinde silinir.",
        "Gelecekte devreye alınacak WhatsApp ve Instagram entegrasyonlarında mesaj verileri yalnızca hizmetin çalışması için gerekli olduğu sürece saklanacak ve silme talebi alındığında kaldırılacaktır. Veri silme adımları için Veri Silme (/data-deletion) sayfasını inceleyebilirsiniz.",
      ],
    },
    {
      heading: "5. Üçüncü Taraf API ve Altyapı Sağlayıcıları",
      paragraphs: [
        "Hizmetlerin çalışması için aşağıdaki üçüncü taraf sağlayıcılar kullanılabilir:",
      ],
      bullets: [
        "Oracle Cloud / Vercel: Bu web sitesinin barındırılması ve sunucu uç noktalarının çalıştırılması; kullanılan yayın adresine göre değişir.",
        "Google Gmail (SMTP yapılandırıldığında): İletişim formu mesajlarının e-posta olarak iletilmesi ve gelen kutusunda tutulması.",
        "Resend (yapılandırıldığında): İletişim formundan gönderilen mesajların e-posta olarak iletilmesi.",
        "Meta Platforms, Inc. (entegrasyonlar devreye alındığında): WhatsApp Business Platform ve Instagram API mesaj iletimi.",
        "Yapay zekâ model sağlayıcıları (AI Şirket OS devreye alındığında): Yanıt taslağı ve sınıflandırma üretimi.",
      ],
    },
    {
      heading: "6. Kullanıcı Hakları ve İletişim",
      paragraphs: [
        "Hakkınızda işlenen verilerle ilgili bilgi alma, düzeltme veya silme talebinde bulunma hakkına sahipsiniz. Taleplerinizi bu sayfanın altındaki iletişim e-postası veya İletişim (/contact) sayfası üzerinden iletebilirsiniz.",
      ],
    },
  ],
};

const en: LegalContent = {
  title: "Privacy Policy",
  intro:
    "This Privacy Policy explains transparently what data is currently processed on this website operated by ButikAI, an independent software startup based in Türkiye, and how data may be processed in our WhatsApp and Instagram integrations currently in development.",
  sections: [
    {
      heading: "1. Data Currently Processed on This Website",
      paragraphs: [
        "This website is an informational site. It does not include user accounts, payments or advertising trackers. Your language choice (TR/EN) is stored only in your browser's localStorage and is not sent to our server.",
        "When you submit the contact form, your name, e-mail address, optional business name, topic and message are forwarded via e-mail solely so we can reply to you. If the e-mail transport is not configured, your message is not sent or stored.",
      ],
    },
    {
      heading: "2. Purpose of Instagram and WhatsApp Integrations",
      paragraphs: [
        "ButikAI is developing integrations using Meta's official WhatsApp Business Platform and Instagram Messaging APIs to help businesses reply to customer messages, classify requests and manage appointment or CRM workflows.",
        "These integrations are currently in development. Once available, connections will only be established with the explicit authorisation of the business account owner.",
      ],
    },
    {
      heading: "3. Data That May Be Processed in Integrations",
      paragraphs: [
        "Once integrations are launched and authorised by a business account, only data within the authorised scope may be processed:",
      ],
      bullets: [
        "WhatsApp or Instagram DM message content and timestamps sent to the connected business account",
        "Sender identifiers provided by Meta APIs (such as username or platform-scoped user ID)",
        "Workflow data required to draft a reply or log a customer/appointment request",
      ],
    },
    {
      heading: "4. Data Retention and Deletion",
      paragraphs: [
        "E-mails received via the contact form are kept in our inbox while handling your inquiry and deleted upon request.",
        "For future WhatsApp and Instagram integrations, message data will only be retained as long as needed to provide the service and will be removed when deletion is requested. See our Data Deletion (/data-deletion) page for instructions.",
      ],
    },
    {
      heading: "5. Third-Party API and Infrastructure Providers",
      paragraphs: [
        "The following third-party providers may be used to operate this website and future integrations:",
      ],
      bullets: [
        "Oracle Cloud / Vercel: Website hosting and server endpoints, depending on the deployment address.",
        "Google Gmail (when SMTP is configured): Delivering contact submissions and retaining messages in our inbox.",
        "Resend (when configured): Delivering contact form submissions via e-mail.",
        "Meta Platforms, Inc. (when integrations launch): WhatsApp Business Platform and Instagram API messaging.",
        "AI model providers (when AI Company OS launches): Generating reply drafts and classifications.",
      ],
    },
    {
      heading: "6. User Rights and Contact",
      paragraphs: [
        "You may request information about, correction of, or deletion of any personal data we hold about you. Please reach out using the contact e-mail below or our Contact (/contact) page.",
      ],
    },
  ],
};

export default function PrivacyPolicyPage() {
  return <LegalDocument tr={tr} en={en} />;
}
