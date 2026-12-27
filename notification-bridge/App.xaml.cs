using System;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Windows.ApplicationModel.Activation;
using Windows.ApplicationModel.Background;
using Windows.Data.Json;
using Windows.Storage;
using Windows.UI.Notifications;
using Windows.UI.Notifications.Management;
using Windows.UI.Xaml;
using Windows.UI.Xaml.Controls;
using Windows.UI.Xaml.Media;
using Windows.UI;

namespace DeskLink.NotificationBridge
{
    sealed partial class App : Application
    {
        const string TaskName = "DeskLinkNotificationChanges";
        const string HeartbeatName = "DeskLinkNotificationHeartbeat";
        static readonly SemaphoreSlim WriteGate = new SemaphoreSlim(1, 1);
        TextBlock status;
        UserNotificationListener listener;
        DispatcherTimer timer;
        public App(){InitializeComponent();}
        static bool Enabled => ApplicationData.Current.LocalSettings.Values.TryGetValue("enabled", out object value) && value is bool b && b;
        protected override async void OnLaunched(LaunchActivatedEventArgs args)
        {
            listener=UserNotificationListener.Current;
            var panel=new StackPanel { Padding=new Thickness(28),Spacing=14,MaxWidth=520,HorizontalAlignment=HorizontalAlignment.Center,VerticalAlignment=VerticalAlignment.Center };
            panel.Children.Add(new TextBlock{Text="DeskLink Notification Bridge",FontSize=26,FontWeight=Windows.UI.Text.FontWeights.SemiBold,TextWrapping=TextWrapping.Wrap});
            panel.Children.Add(new TextBlock{Text="Share the text and application name of active Windows notifications with your paired DeskLink phone. Nothing is sent to the internet. You can disable sharing at any time.",FontSize=15,TextWrapping=TextWrapping.Wrap});
            status=new TextBlock{Text="Checking notification access…",TextWrapping=TextWrapping.Wrap,Foreground=new SolidColorBrush(Color.FromArgb(255,131,224,190))};panel.Children.Add(status);
            var enable=new Button{Content="Enable notification access",HorizontalAlignment=HorizontalAlignment.Stretch};enable.Click+=async(s,e)=>{try{await Enable();}catch(Exception ex){status.Text=ex.Message;}};panel.Children.Add(enable);
            var disable=new Button{Content="Disable sharing and erase local snapshot",HorizontalAlignment=HorizontalAlignment.Stretch};disable.Click+=async(s,e)=>{try{ApplicationData.Current.LocalSettings.Values["enabled"]=false;Unregister();await Snapshot();status.Text="Sharing disabled.";}catch(Exception ex){status.Text=ex.Message;}};panel.Children.Add(disable);
            var refresh=new Button{Content="Refresh now",HorizontalAlignment=HorizontalAlignment.Stretch};refresh.Click+=async(s,e)=>{try{await Snapshot();UpdateStatus();}catch(Exception ex){status.Text=ex.Message;}};panel.Children.Add(refresh);
            Window.Current.Content=new ScrollViewer{Content=panel};Window.Current.Activate();
            // Use a light foreground refresh as well as the OS notification-change trigger.
            timer?.Stop();timer=new DispatcherTimer{Interval=TimeSpan.FromSeconds(15)};timer.Tick+=async(s,e)=>{try{if(Enabled)await Snapshot();}catch(Exception ex){status.Text=ex.Message;}};timer.Start();
            try{await Snapshot();UpdateStatus();}catch(Exception ex){status.Text=ex.Message;}
        }
        // The host uses an execution alias with one fixed, non-interactive command.
        // Do not construct or activate a window, request consent, or exit an
        // already-open settings window during this activation.
        protected override async void OnActivated(IActivatedEventArgs args)
        {
            if (!(args is CommandLineActivatedEventArgs command))
            {
                base.OnActivated(args);
                return;
            }
            var operation = command.Operation;
            var deferral = operation.GetDeferral();
            try
            {
                if (!string.Equals((operation.Arguments ?? "").Trim(), "--refresh", StringComparison.Ordinal))
                {
                    operation.ExitCode = 2;
                    return;
                }
                await Snapshot();
                if (Enabled && UserNotificationListener.Current.GetAccessStatus() == UserNotificationListenerAccessStatus.Allowed)
                    EnsureBackgroundTasks();
                operation.ExitCode = 0;
            }
            catch (Exception) { operation.ExitCode = 1; }
            finally { deferral.Complete(); }
        }

        static bool EnsureBackgroundTasks()
        {
            if (!Enabled || UserNotificationListener.Current.GetAccessStatus() != UserNotificationListenerAccessStatus.Allowed) return false;
            var access = BackgroundExecutionManager.GetAccessStatus();
            if (access == BackgroundAccessStatus.DeniedByUser ||
                access == BackgroundAccessStatus.DeniedBySystemPolicy ||
                access == BackgroundAccessStatus.Unspecified) return false;
            var names = BackgroundTaskRegistration.AllTasks.Values.Select(task => task.Name).ToArray();
            if (!names.Contains(TaskName))
            {
                var builder = new BackgroundTaskBuilder { Name = TaskName };
                builder.SetTrigger(new UserNotificationChangedTrigger(NotificationKinds.Toast));
                builder.Register();
            }
            if (!names.Contains(HeartbeatName))
            {
                var heartbeat = new BackgroundTaskBuilder { Name = HeartbeatName };
                heartbeat.SetTrigger(new TimeTrigger(15, false));
                heartbeat.Register();
            }
            return true;
        }
        void UpdateStatus()
        {
            if (status == null) return;
            if (!Enabled) { status.Text = "Sharing is disabled."; return; }
            var access = listener.GetAccessStatus();
            var names = BackgroundTaskRegistration.AllTasks.Values.Select(task => task.Name).ToArray();
            var background = names.Contains(TaskName) && names.Contains(HeartbeatName);
            status.Text = "Windows access: " + access + ". " +
                (background ? "Background refresh registered." : "Background refresh not registered. Enable notification access again if needed.") +
                " Enable Windows notification mirroring in the DeskLink tray menu as well.";
        }
        async Task Enable()
        {
            var access=await listener.RequestAccessAsync();if(access!=UserNotificationListenerAccessStatus.Allowed){ApplicationData.Current.LocalSettings.Values["enabled"]=false;await Snapshot();status.Text="Access not granted. Check Windows Settings > Privacy & security > Notifications.";return;}
            ApplicationData.Current.LocalSettings.Values["enabled"]=true;
            await Snapshot();try{
                await BackgroundExecutionManager.RequestAccessAsync();
                status.Text=EnsureBackgroundTasks()?"Notification mirror enabled. Background changes are handled by Windows.":"Mirroring active while this app is open. Background execution was denied.";
            }catch(Exception ex){status.Text="Foreground mirroring enabled. Background registration failed: "+ex.Message;}
        }
        static void Unregister(){foreach(var task in BackgroundTaskRegistration.AllTasks.Values.Where(t=>t.Name==TaskName||t.Name==HeartbeatName).ToArray())task.Unregister(true);}
        static string Trim(string s,int max){s=s??"";return s.Length>max?s.Substring(0,max):s;}
        static async Task Snapshot()
        {
            await WriteGate.WaitAsync();try{
                var root=new JsonObject();var items=new JsonArray();var l=UserNotificationListener.Current;
                var allowed=Enabled&&l.GetAccessStatus()==UserNotificationListenerAccessStatus.Allowed;
                root["state"]=JsonValue.CreateStringValue(allowed?"allowed":Enabled?"denied":"disabled");root["updated"]=JsonValue.CreateStringValue(DateTimeOffset.UtcNow.ToString("o"));
                if(allowed){try{var all=await l.GetNotificationsAsync(NotificationKinds.Toast);foreach(var n in all.OrderByDescending(x=>x.CreationTime).Take(200)){
                    try{var binding=n.Notification.Visual.GetBinding(KnownNotificationBindings.ToastGeneric);if(binding==null)continue;var elements=binding.GetTextElements();var obj=new JsonObject();obj["id"]=JsonValue.CreateStringValue(n.Id+"-"+n.CreationTime.ToUnixTimeMilliseconds());obj["app"]=JsonValue.CreateStringValue(Trim(n.AppInfo.DisplayInfo.DisplayName,100));obj["title"]=JsonValue.CreateStringValue(Trim(elements.FirstOrDefault()?.Text,200));obj["body"]=JsonValue.CreateStringValue(Trim(string.Join("\n",elements.Skip(1).Select(t=>t.Text)),1000));obj["time"]=JsonValue.CreateStringValue(n.CreationTime.ToLocalTime().ToString("yyyy-MM-dd HH:mm"));items.Add(obj);}catch(Exception){/* one unreadable toast must not block the rest */}
                }}catch(Exception){root["state"]=JsonValue.CreateStringValue("unavailable");items=new JsonArray();}}
                if (!Enabled || l.GetAccessStatus()!=UserNotificationListenerAccessStatus.Allowed)
                {
                    root["state"]=JsonValue.CreateStringValue(Enabled?"denied":"disabled");
                    items=new JsonArray();
                }
                root["items"]=items;var folder=ApplicationData.Current.LocalFolder;var temp=await folder.CreateFileAsync("notifications.tmp",CreationCollisionOption.ReplaceExisting);await FileIO.WriteTextAsync(temp,root.Stringify());await temp.RenameAsync("notifications.json",NameCollisionOption.ReplaceExisting);
            }finally{WriteGate.Release();}
        }
        protected override async void OnBackgroundActivated(BackgroundActivatedEventArgs args){base.OnBackgroundActivated(args);var deferral=args.TaskInstance.GetDeferral();try{await Snapshot();}catch(Exception){}finally{deferral.Complete();}}
    }
}
