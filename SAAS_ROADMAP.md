# Faz 15 · SaaS mimari yol haritası

Bu hazırlık bir mimari karar kaydıdır. Uygulama sırası pilot kanıtları, müşteri
talebi ve patron kararıyla belirlenir. Ücretli abonelik veya dış dağıtım yapılmaz.

| Adım | Tasarım | Kabul kanıtı |
| --- | --- | --- |
| 1 · Tenant kimliği | Company kapsamını koru. Kullanıcı üyeliğini tenant ve rol ile modelle. Etkin tenant kimliğini oturumdaki üyelikten çöz. | Aynı kullanıcı iki şirkette farklı rollerle çalışır. Bir şirketteki yetki diğerine taşınmaz. |
| 2 · Veri izolasyonu | Önce tenant alanlarını geri doldur, sonra yabancı anahtarları tenant ile birleştir. PostgreSQL RLS'yi açık işlem bağlamında uygula. Worker, dosya, arşiv, görev ve cache anahtarları tenant kapsamı taşır. | Şirketler arası API, iş kuyruğu, depolama, dışa aktarım ve restore regresyonları geçer. |
| 3 · Abonelik ve faturalama | Plan, hak ve gerçek tahsilat ayrı kayıtlar olur. Finans defterine yalnızca doğrulanmış ödeme olayları yazılır. Harcama rezervasyonu tenant ve sağlayıcı bütçesini birlikte kontrol eder. | Tekrarlanan ödeme olayları tek kayıt üretir. Abonelik iptali erişimi yalnızca ilgili tenant için değiştirir. |
| 4 · Şirket şablonları ve departmanlar | Şablonlar sürümlü ve tenant'a kopyalanabilir. Her değişiklik izin, iş akışı ve rol farkını görünür kılar. | Aynı şablonla kurulan şirketler bağımsız güncellenebilir ve kaynak sürümü izlenebilir. |
| 5 · Agent marketplace | Sürümlü ajan manifestosu, kaynak, izin, bütçe ve veri erişimi bildirir. Patron kurulumu ve her izin değişikliğini onaylar. | Tenant dışı kaynak erişimi reddedilir. Yetki artışı ayrı onay ve audit kaydı gerektirir. |
| 6 · White-label | Marka, alan adı ve e-posta kimliğini tenant kapsamına al. Alan adı sahipliğini doğrula. CSP ve URL üretiminde doğrulanmış alan adlarını kullan. | TLS yenileme, alan adı sahipliği ve doğru tenant yönlendirmesi sınanır. |

İlk migrasyonlar geriye uyumlu eklemelerle başlar. Tenant sütunlarını doldurma,
okuma ve yazmayı doğrulama, zorunlu kısıtları etkinleştirme ve eski yolları
kaldırma ayrı sürümlerdir. Geçiş öncesi deneme yedeği alınır. Geri dönüşte
uyumlu uygulama sürümü ve doğrulanmış veri kopyası kullanılır.

Mevcut uygulamada tenant altyapısının başlangıcı şirket kapsamlı sorgular ve
çapraz şirket regresyonudur. Üyelik rolleri, RLS, abonelik, faturalama,
marketplace ve white-label uygulaması pilot verisiyle önceliklendirilecek
işlerdir.
