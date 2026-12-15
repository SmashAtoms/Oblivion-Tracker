using Mutagen.Bethesda;
using Mutagen.Bethesda.Oblivion;
using Mutagen.Bethesda.Plugins;
using Mutagen.Bethesda.Plugins.Records;
using System.Text.Json;
using System.Text;
Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
foreach(var path in args) {
    using var mod = OblivionMod.CreateFromBinaryOverlay(new ModPath(ModKey.FromNameAndExtension(Path.GetFileName(path)),path), OblivionRelease.Oblivion);
    var counts=new Dictionary<string,int>();
    foreach (var r in mod.EnumerateMajorRecords()) {
        var sig=r.GetType().Name.Replace("BinaryOverlay","");
        string name=r switch {
            IQuestGetter q=>q.Name,
            IWeaponGetter w=>w.Name,
            IArmorGetter a=>a.Name,
            INpcGetter n=>n.Name,
            IPlacedObjectGetter o=>o.MapMarker?.Name,
            _=>null
        };
        counts[sig]=counts.GetValueOrDefault(sig)+1;
        if(name!=null)
            Console.WriteLine(JsonSerializer.Serialize(new {p=Path.GetFileName(path),sig,id=r.FormKey.ToString(),ed=r.EditorID,name,stages=(r as IQuestGetter)?.Stages.Count}));
    }
    Console.WriteLine(JsonSerializer.Serialize(new {p=Path.GetFileName(path),counts}));
}
