from core.detectormp import VideoAnalyzer
#from notificaciones import send_push_notification
# Puedes cambiar esta URL por otra o usar 0 para webcam en tiempo real
# persona se cae 
#video_url = "https://media.istockphoto.com/id/1446309379/video/accident-occurred-in-the-warehouse-work-risk-concept-warehouse-safety-protection.mp4?s=mp4-640x640-is&k=20&c=t9S6PA-RRS5-MyRYhn5-Hq1jdtK9qY7i9pyIDzzGCuE="
#persona sale de la vista
#video_url = "https://media.istockphoto.com/id/1081146836/video/leaving-home-with-bike.mp4?s=mp4-640x640-is&k=20&c=6kh7cHYPMt9NZCo7BIq0HdQOXMeJgZy1S5nW3axlq24="
#caida de una persona
#video_url = "https://media.istockphoto.com/id/1273516586/video/warehouse-worker-has-work-related-accident-falls-while-trying-to-pick-up-cardboard-box-from.mp4?s=mp4-640x640-is&k=20&c=x0otI68snhq5XodSRbaGg6YyTZ7x0oG3Kd3upXrm3dU="
#anciano se cae
video_url = "https://www.shutterstock.com/shutterstock/videos/3394135869/preview/stock-footage-asian-caregiver-helping-senior-male-from-falling-on-the-ground-at-home-elderly-older-patient.webm"
token = "fofdsla2TcCp9W2qGRWqFq:APA91bH0vjnlwmrwtfIUk2GIsxQ6sJ3HT8wNVsuI63JCPAbvzmsz-FsEsccbwIe7cknls7acQEQKWhrzulhgmpSrgVfhoD1Q6CzhBTPmA2d40QgvzLQBllw" # Reemplaza con el token de tu dispositivo
if __name__ == "__main__":
    analyzer = VideoAnalyzer(video_url, user_token=token)
    analyzer.start_detection()
