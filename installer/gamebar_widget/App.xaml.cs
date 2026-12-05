using Microsoft.Gaming.XboxGameBar;
using Windows.ApplicationModel.Activation;
using Windows.UI.Xaml;
using Windows.UI.Xaml.Controls;

namespace AqimGameBarWidget
{
    sealed partial class App : Application
    {
        private XboxGameBarWidget _widget;

        public App()
        {
            InitializeComponent();
        }

        protected override void OnActivated(IActivatedEventArgs args)
        {
            if (args.Kind == ActivationKind.Protocol)
            {
                var protocolArgs = args as IProtocolActivatedEventArgs;
                if (protocolArgs != null && protocolArgs.Uri.Scheme == "ms-gamebarwidget")
                {
                    var widgetArgs = args as XboxGameBarWidgetActivatedEventArgs;
                    if (widgetArgs != null && widgetArgs.IsLaunchActivation)
                    {
                        var rootFrame = new Frame();
                        Window.Current.Content = rootFrame;
                        _widget = new XboxGameBarWidget(
                            widgetArgs,
                            Window.Current.CoreWindow,
                            rootFrame);
                        rootFrame.Navigate(typeof(WidgetPage), _widget);
                        Window.Current.Activate();
                    }
                }
            }
        }
    }
}
