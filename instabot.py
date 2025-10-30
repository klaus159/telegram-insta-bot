import os
import instaloader
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import re
import shutil 

# TELEGRAM BOT TOKEN
TOKEN = "8483304653:AAFWZrh_nkusx5_yfwPpb0av9MiP4DL4L_A"

# INSTAGRAM GİRİŞ BİLGİLERİ (Kısıtlamaları aşmak için)
INSTA_USERNAME = "zaq32025" 
INSTA_PASSWORD = "klausxpp" 

# Instaloader nesnesi oluşturun
L = instaloader.Instaloader()

def login_instaloader():
    """Instaloader'ı verilen Instagram hesabıyla oturum açmaya çalışır."""
    try:
        if INSTA_USERNAME and INSTA_PASSWORD:
            print("Instaloader oturum açmayı deniyor...")
            
            # Oturum dosyasının kaydedileceği dizini belirle
            # Instaloader, oturum bilgisini kaydederek her seferinde tekrar şifre girmeyi engeller
            session_dir = os.path.join(os.getcwd(), INSTA_USERNAME)
            
            # Eğer daha önce bir oturum dosyası kaydettiysek onu yükleriz
            if os.path.exists(session_dir):
                print(f"[{INSTA_USERNAME}] için kayıtlı oturum yükleniyor...")
                L.load_session_from_file(INSTA_USERNAME, session_dir)
            else:
                # Oturum dosyası yoksa yeniden giriş yapar ve kaydeder
                L.login(INSTA_USERNAME, INSTA_PASSWORD)
                L.save_session_to_file(INSTA_USERNAME, session_dir)
                print(f"[{INSTA_USERNAME}] hesabı ile başarılı bir şekilde giriş yapıldı.")
            
            # Instaloader ayarlarını yapılandırma (oturum açtıktan sonra)
            L.compress_json = False # JSON dosyalarını sıkıştırma
            L.fast_update = True     # Hızlı güncelleme modu
            
        else:
            print("Instaloader anonim olarak çalışıyor (Insta giriş bilgisi sağlanmadı).")
            
    except Exception as e:
        print(f"Instaloader giriş hatası: {e}. Bot anonim olarak devam edecek.")
        print("Lütfen kullanıcı adı ve şifrenizin doğru olduğundan emin olun.")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/start komutunu işler."""
    await update.message.reply_text('Merhaba! Ben Instagram Video İndirici Botunuz. Bana bir Instagram **gönderi** veya **reel** bağlantısı gönderin, ben de videoyu size göndereyim.')

async def handle_instagram_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Kullanıcıdan gelen Instagram bağlantısını işler ve videoyu indirir/gönderir."""
    url = update.message.text
    user_id = update.effective_user.id
    
    # Instagram URL'si kontrolü
    if re.match(r'https?:\/\/(?:www\.)?instagram\.com\/(p|reel|tv)\/([a-zA-Z0-9_-]+)', url):
        await update.message.reply_text("Bağlantı algılandı. Lütfen bekleyin, indirme işlemi başlıyor...")
        
        # Kullanıcıya özel indirme klasörü oluştur
        download_folder = f'downloads_{user_id}'
        
        # Eğer klasör varsa silinmesi, yoksa oluşturulması daha temiz bir ortam sağlar
        if os.path.exists(download_folder):
             shutil.rmtree(download_folder)
        os.makedirs(download_folder)

        try:
            match = re.search(r'instagram\.com\/(?:p|reel|tv)\/([a-zA-Z0-9_-]+)', url)
            shortcode = match.group(1)
            
            post = instaloader.Post.from_shortcode(L.context, shortcode)
            
            if post.is_video:
                # Video dosyasını indir
                L.download_post(post, target=download_folder)
                
                downloaded_file = None
                
                # Klasördeki ilk MP4 dosyasını bulmaya çalışır
                for filename in os.listdir(download_folder):
                    if filename.endswith('.mp4'):
                        downloaded_file = os.path.join(download_folder, filename)
                        break

                if downloaded_file and os.path.exists(downloaded_file):
                    await update.message.reply_text("Video Gönderiliyor...")
                    
                    # Videoyu Telegram'a gönder
                    with open(downloaded_file, 'rb') as video_file:
                        await update.message.reply_video(
                            video=video_file, 
                            caption=f"🎥 **İndirildi:**\n[Gönderiye Git]({url})",
                            parse_mode='Markdown'
                        )
                    
                    await update.message.reply_text(f"İşlem tamamlandı! Yeniden kullanmak için bir link daha gönderebilirsiniz.")
                else:
                    await update.message.reply_text("Üzgünüm, indirme başarılı oldu ANCAK video dosyası bulunamadı. Lütfen herkese açık ve tek bir video içeren bir bağlantı gönderdiğinizden emin olun.")
                    
            else:
                await update.message.reply_text("Üzgünüm, bu bir video değil (bir resim, fotoğraf veya çoklu gönderi olabilir). Botum sadece videoları indirir.")

        except instaloader.exceptions.PostException:
            await update.message.reply_text("Üzgünüm, gönderi bulunamadı, silinmiş olabilir veya hesabınıza giriş yapılmasına rağmen herkese açık olmayabilir.")
        except Exception as e:
            print(f"Genel hata oluştu: {e}") 
            await update.message.reply_text(f"İndirme sırasında beklenmedik bir hata oluştu. Lütfen daha sonra tekrar deneyin.")
        
        finally:
            # İndirme klasörünü temizle
            try:
                if os.path.exists(download_folder):
                     shutil.rmtree(download_folder)
            except OSError:
                 pass 
            
    else:
        # Instagram bağlantısı değilse
        await update.message.reply_text('Lütfen bana **geçerli** bir Instagram gönderi veya reel bağlantısı gönderin.')


def main() -> None:
    """Botu başlatır."""
    
    # Instaloader'ı Instagram hesabıyla giriş yapmaya çalıştır
    login_instaloader()
    
    # Uygulama oluşturucu
    application = ApplicationBuilder().token(TOKEN).build()

    # Komut işleyicileri ekle
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_instagram_link))

    print("Bot çalışıyor... Telegram'da denemeye başlayabilirsiniz.")
    application.run_polling()

if __name__ == '__main__':
    main()