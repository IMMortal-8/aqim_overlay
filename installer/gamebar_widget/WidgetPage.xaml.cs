using System;
using System.Net.Http;
using System.Threading.Tasks;
using Microsoft.Gaming.XboxGameBar;
using Windows.Data.Json;
using Windows.UI;
using Windows.UI.Xaml;
using Windows.UI.Xaml.Controls;
using Windows.UI.Xaml.Media;
using Windows.UI.Xaml.Navigation;

namespace AqimGameBarWidget
{
    public sealed partial class WidgetPage : Page
    {
        private const string StateUrl = "http://127.0.0.1:47821/state";
        private const string DismissUrl = "http://127.0.0.1:47821/dismiss";

        private static readonly HttpClient Http = new HttpClient { Timeout = TimeSpan.FromSeconds(2) };
        private readonly DispatcherTimer _timer = new DispatcherTimer();
        private XboxGameBarWidget _widget;

        public WidgetPage()
        {
            InitializeComponent();
            _timer.Interval = TimeSpan.FromSeconds(1);
            _timer.Tick += async (s, e) => await PollStateAsync();
        }

        protected override void OnNavigatedTo(NavigationEventArgs e)
        {
            _widget = e.Parameter as XboxGameBarWidget;
            _timer.Start();
            _ = PollStateAsync();
        }

        private async Task PollStateAsync()
        {
            try
            {
                string raw = await Http.GetStringAsync(StateUrl);
                JsonObject obj = JsonObject.Parse(raw);

                string urgency = obj.GetNamedString("urgency", "calm");
                string badge = obj.GetNamedString("badge_text", "🕌 أَقِمْ");
                string msg = obj.GetNamedString("message_text", "");
                string countdown = obj.GetNamedString("countdown_text", "--:--");
                string sub = obj.GetNamedString("sub_label", "");
                string city = obj.GetNamedString("city_name", "");
                double progress = obj.GetNamedNumber("progress_ratio", 0.0);

                Color accent = Color.FromArgb(255, 16, 185, 129); // Emerald
                if (urgency == "warning") accent = Color.FromArgb(255, 245, 158, 11); // Amber
                else if (urgency == "urgent") accent = Color.FromArgb(255, 239, 68, 68); // Red

                BadgeText.Text = badge;
                BadgeText.Foreground = new SolidColorBrush(accent);
                CardBorder.BorderBrush = new SolidColorBrush(Color.FromArgb(145, accent.R, accent.G, accent.B));
                CountdownText.Text = countdown;
                MessageText.Text = string.IsNullOrWhiteSpace(msg) ? $"الصلاة القادمة ({city})" : msg;
                FooterText.Text = string.IsNullOrWhiteSpace(city) ? sub : $"{sub} • {city}";

                if (progress > 0.0)
                {
                    IqamahProgress.Visibility = Visibility.Visible;
                    IqamahProgress.Value = Math.Max(4, (1.0 - progress) * 100.0);
                    IqamahProgress.Foreground = new SolidColorBrush(accent);
                }
                else
                {
                    IqamahProgress.Visibility = Visibility.Collapsed;
                }
            }
            catch
            {
                BadgeText.Text = "🕌 أَقِمْ — بانتظار التطبيق";
                CountdownText.Text = "--:--";
                MessageText.Text = "شغّل تطبيق AqimOverlay ليظهر العدّاد هنا فوق اللعبة.";
                IqamahProgress.Visibility = Visibility.Collapsed;
            }
        }

        private async void DismissBtn_Click(object sender, RoutedEventArgs e)
        {
            try
            {
                await Http.PostAsync(DismissUrl, new StringContent(""));
                await PollStateAsync();
            }
            catch { }
        }
    }
}
