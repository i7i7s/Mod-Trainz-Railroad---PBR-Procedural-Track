//=============================================================================
// File: id1067_pointmachine.gs
// Desc: ID Track 1067 Concrete PBR - mesin wesel BSG 9 (kind "mojunction").
//       Setiap kali arah wesel berubah, script:
//         1. memutar suara soundscript dengan trigger "pm_throw"
//            (id1067_pm_throw.wav: relay, motor, buka kunci, kunci, berhenti)
//         2. menggerakkan mesh "rod" (stang penggerak + klem) dengan animasi .kin
//       Badan mesin ada di mesh "body" yang tidak pernah disentuh engine.
//       mesh mode0/mode1 hanya dummy kecil tersembunyi (format KIND MOJunction
//       menukar keduanya saat wesel dipindah).
//
//       Frame animasi stang (30 fps):
//         0 .. 12    motor mulai, kunci dilepas (stang diam)
//         12 .. 108  stang bergeser 122,5 mm
//         108 .. 120 penguncian, motor berhenti
//       Arah DIRECTION_LEFT -> frame 0, arah lain -> frame akhir.
//
//       Parameter di container "extensions" config.txt (opsional):
//         throw-time-821653      lama gerak penuh dalam detik (default 4.0)
//         rod-end-frame-821653   frame posisi terbalik (default 120)
//         invert-821653          1 = tukar arah stang terhadap arah wesel
//=============================================================================
include "junction.gs"


class ID1067PointMachine isclass Junction
{
  float m_throwTime;
  float m_endFrame;
  bool m_invert;
  int m_lastDir;


  //=============================================================================
  // Name: MoveRod
  // Desc: Menggerakkan stang ke posisi yang sesuai arah wesel 'dir'.
  // Parm: instant - true = lompat langsung (saat dimuat), false = animasi.
  //=============================================================================
  void MoveRod(int dir, bool instant)
  {
    if (!HasMesh("rod"))
      return;

    bool reverse = (dir != JunctionBase.DIRECTION_LEFT);
    if (m_invert)
      reverse = !reverse;

    float endFrame = m_endFrame;
    float frameCount = GetMeshAnimationFrameCount("rod");
    if (frameCount > 1.0 and endFrame > frameCount - 1.0)
      endFrame = frameCount - 1.0;

    float target = 0.0;
    if (reverse)
      target = endFrame;

    if (instant or m_throwTime <= 0.0 or endFrame <= 0.0)
    {
      SetMeshAnimationFrame("rod", target);
      return;
    }

    // dipindah lagi saat stang masih bergerak: waktu sebanding sisa jarak
    float dist = target - GetMeshAnimationFrame("rod");
    if (dist < 0.0)
      dist = -dist;
    float duration = m_throwTime * dist / endFrame;
    if (duration < 0.05)
      duration = 0.05;

    SetMeshAnimationFrame("rod", target, duration);
  }


  //=============================================================================
  // Name: SyncAfterLoad
  // Desc: Arah wesel belum tentu tersedia saat Init; sesuaikan posisi stang
  //       sekali lagi setelah junction selesai dimuat (tanpa suara).
  //=============================================================================
  thread void SyncAfterLoad(void)
  {
    Sleep(0.5);
    m_lastDir = GetDirection();
    MoveRod(m_lastDir, true);
  }


  //=============================================================================
  // Name: OnToggled
  // Desc: Pesan "Junction","Toggled" dari junction ini (juga versi broadcast
  //       lama). Suara + animasi hanya dijalankan bila arah benar-benar berubah,
  //       sehingga pesan ganda tidak memutar suara dua kali.
  //=============================================================================
  void OnToggled(Message msg)
  {
    int dir = GetDirection();
    if (dir == m_lastDir)
      return;
    m_lastDir = dir;

    PlaySoundScriptEvent("pm_throw");
    MoveRod(dir, false);
  }


  public void Init(Asset asset)
  {
    inherited(asset);

    Soup ext = asset.GetConfigSoupCached().GetNamedSoup("extensions");
    m_throwTime = ext.GetNamedTagAsFloat("throw-time-821653", 4.0);
    m_endFrame = ext.GetNamedTagAsFloat("rod-end-frame-821653", 120.0);
    m_invert = ext.GetNamedTagAsBool("invert-821653", false);

    AddHandler(me, "Junction", "Toggled", "OnToggled");

    m_lastDir = GetDirection();
    MoveRod(m_lastDir, true);
    SyncAfterLoad();
  }
};
