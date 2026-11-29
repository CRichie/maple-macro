using HIDMaestro;
using System.Runtime.InteropServices;

if (args.Length != 1 || (args[0] != "install" && args[0] != "probe" && args[0] != "test" && args[0] != "serve"))
{
    Console.Error.WriteLine("Usage: HIDBridge install");
    return 2;
}
try
{
    using var ctx = new HMContext();
    if (args[0] == "install")
    {
        ctx.InstallDriver();
        File.WriteAllText(Path.Combine(AppContext.BaseDirectory, "install-result.txt"), "InstallDriver completed.");
        Console.WriteLine("InstallDriver completed.");
    }
    else if (args[0] == "probe")
    {
        ctx.LoadDefaultProfiles();
        using var keyboard = ctx.CreateController(ctx.GetProfile("keychron-q6")!);
        File.WriteAllText(Path.Combine(AppContext.BaseDirectory, "probe-result.txt"), "Keyboard created; no key events sent.");
        Console.WriteLine("Keyboard created; no key events sent.");
        Thread.Sleep(10000);
    }
    else if (args[0] == "serve")
    {
        ctx.LoadDefaultProfiles();
        using var keyboard = ctx.CreateController(ctx.GetProfile("keychron-q6")!);
        Console.WriteLine("READY");
        Console.Out.Flush();
        try
        {
            string? line;
            while ((line = Console.ReadLine()) != null)
            {
                if (line == "quit") break;
                if (line == "up") keyboard.SubmitKeyboard(HMKeyModifiers.None, ReadOnlySpan<HMKey>.Empty);
                else if (line.StartsWith("down ") && int.TryParse(line.AsSpan(5), out int vk))
                {
                    var (key, mods) = Native.Map(vk);
                    keyboard.SubmitKeyboard(mods, key == HMKey.None ? ReadOnlySpan<HMKey>.Empty : new[] { key });
                }
                else throw new ArgumentException("Unknown input request");
                Console.WriteLine("OK");
                Console.Out.Flush();
            }
        }
        finally { keyboard.SubmitKeyboard(HMKeyModifiers.None, ReadOnlySpan<HMKey>.Empty); }
    }
    else
    {
        ctx.LoadDefaultProfiles();
        using var keyboard = ctx.CreateController(ctx.GetProfile("keychron-q6")!);
        using var form = new Form { Text = "Virtual keyboard test", Width = 500, Height = 180, TopMost = true, KeyPreview = true, ImeMode = ImeMode.Disable };
        var box = new TextBox { Left = 15, Top = 45, Width = 430, ImeMode = ImeMode.Disable };
        form.Controls.Add(box);
        int downs = 0, ups = 0, tick = 0, sentTick = 0; bool sent = false; var observed = new System.Text.StringBuilder();
        form.KeyDown += (_, e) => { observed.Append($"down:{e.KeyValue} "); if (e.KeyCode == Keys.A) downs++; };
        form.KeyUp += (_, e) => { observed.Append($"up:{e.KeyValue} "); if (e.KeyCode == Keys.A) ups++; };
        var timer = new System.Windows.Forms.Timer { Interval = 700 };
        timer.Tick += (_, _) => {
            tick++;
            if (tick == 1) { form.Activate(); box.Focus(); keyboard.SubmitKeyboard(HMKeyModifiers.None, ReadOnlySpan<HMKey>.Empty); }
            if (tick >= 10 && !sent && Native.GetForegroundWindow() == form.Handle) {
                keyboard.SubmitKeyboard(HMKeyModifiers.None, new[] { HMKey.A });
                sent = true; sentTick = tick;
            }
            if (sent && tick == sentTick + 1) keyboard.SubmitKeyboard(HMKeyModifiers.None, ReadOnlySpan<HMKey>.Empty);
            if ((sent && tick == sentTick + 2) || tick >= 60) { timer.Stop(); form.Close(); }
        };
        form.Shown += (_, _) => timer.Start();
        try { Application.Run(form); }
        finally { keyboard.SubmitKeyboard(HMKeyModifiers.None, ReadOnlySpan<HMKey>.Empty); }
        File.WriteAllText(Path.Combine(AppContext.BaseDirectory, "test-result.txt"), $"sent={sent} down={downs} up={ups} text={box.Text} observed={observed}");
    }
    return 0;
}
catch (Exception ex)
{
    if (args[0] != "serve") File.WriteAllText(Path.Combine(AppContext.BaseDirectory, args[0] + "-result.txt"), ex.ToString());
    Console.Error.WriteLine(ex);
    return 1;
}

static class Native
{
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    public static (HMKey, HMKeyModifiers) Map(int vk)
    {
        if (vk >= 0x41 && vk <= 0x5a) return ((HMKey)(4 + vk - 0x41), HMKeyModifiers.None);
        if (vk >= 0x31 && vk <= 0x39) return ((HMKey)(0x1e + vk - 0x31), HMKeyModifiers.None);
        if (vk == 0x30) return ((HMKey)0x27, HMKeyModifiers.None);
        if (vk >= 0x70 && vk <= 0x7b) return ((HMKey)(0x3a + vk - 0x70), HMKeyModifiers.None);
        return vk switch {
            0x10 => (HMKey.None, HMKeyModifiers.LeftShift), 0x11 => (HMKey.None, HMKeyModifiers.LeftControl),
            0x12 => (HMKey.None, HMKeyModifiers.LeftAlt), 0x20 => (HMKey.Space, HMKeyModifiers.None),
            0x21 => (HMKey.PageUp, HMKeyModifiers.None), 0x22 => (HMKey.PageDown, HMKeyModifiers.None),
            0x23 => (HMKey.End, HMKeyModifiers.None), 0x24 => (HMKey.Home, HMKeyModifiers.None),
            0x25 => (HMKey.Left, HMKeyModifiers.None), 0x26 => (HMKey.Up, HMKeyModifiers.None),
            0x27 => (HMKey.Right, HMKeyModifiers.None), 0x28 => (HMKey.Down, HMKeyModifiers.None),
            0x2d => (HMKey.Insert, HMKeyModifiers.None), 0x2e => (HMKey.Delete, HMKeyModifiers.None),
            _ => throw new ArgumentOutOfRangeException(nameof(vk), vk, "Unsupported virtual key")
        };
    }
}
