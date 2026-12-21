using UnityEngine;
using UnityEngine.InputSystem;

/// Sudut pandang kamera (dipilih lewat tombol di HUD atau tombol C). Unscaled time supaya halus saat slow-motion.
public class CameraRig : MonoBehaviour
{
    public enum Mode { Follow, Side, Front, Orbit, Head, Drone, TopDown, Broadcast, Overview, Showcase }
    public static readonly string[] ModeNames =
        { "Belakang", "Samping", "Depan", "Orbit", "Mata pelari", "Drone", "Atas", "Siaran TV", "Stadion", "Showcase" };
    public const int Selectable = 9;   // semua kecuali Showcase

    public Transform target;
    public Mode mode = Mode.Showcase;
    public float damping = 6f;

    Camera cam;
    Transform head, headOf;
    float yaw = 60f, pitch = 12f, dist = 4.5f;

    void Awake() => cam = GetComponent<Camera>();

    public void Cycle() => mode = (Mode)(((int)mode + 1) % Selectable);

    void LateUpdate()
    {
        float dt = Time.unscaledDeltaTime, fov = 50f;
        Vector3 pos, look;
        if (target != headOf)
        {
            headOf = target;
            var anim = target ? target.GetComponentInChildren<Animator>() : null;
            head = anim && anim.isHuman ? anim.GetBoneTransform(HumanBodyBones.Head) : null;
        }
        if (mode == Mode.Overview || !target)
        {
            pos = new Vector3(70f, 75f, 110f);
            look = new Vector3(0f, 0f, 5f);
        }
        else
        {
            Vector3 t = target.position, f = target.forward, r = target.right, up = Vector3.up;
            switch (mode)
            {
                case Mode.Side: pos = t - r * 4.2f + up * 1.05f; look = t + up * 0.95f; break;
                case Mode.Front: pos = t + f * 4.5f + up * 1.4f; look = t + up * 1.0f; break;
                case Mode.Head:
                    // langsung tanpa damping: kamera ikut naik-turun kepala seperti pandangan pelari
                    var eye = (head ? head.position : t + up * 1.62f) + f * 0.16f + up * 0.04f;
                    transform.SetPositionAndRotation(eye, Quaternion.LookRotation(f * 10f - up * 1.2f));
                    cam.fieldOfView = 70f;
                    return;
                case Mode.Drone: pos = t - f * 10f + up * 7f; look = t + f * 6f; break;
                case Mode.TopDown:
                    pos = t + up * 22f;
                    transform.position = Vector3.Lerp(transform.position, pos, 1f - Mathf.Exp(-damping * dt));
                    transform.rotation = Quaternion.LookRotation(Vector3.down, f);
                    cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, 50f, 1f - Mathf.Exp(-4f * dt));
                    return;
                case Mode.Broadcast:
                    // kamera di luar lintasan (rel tribun), sejajar pelari, zoom tele seperti siaran atletik
                    var axis = new Vector3(Mathf.Clamp(t.x, -TrackPath.Straight / 2f, TrackPath.Straight / 2f), 0f, 0f);
                    var outward = (new Vector3(t.x, 0f, t.z) - axis).normalized;
                    pos = t + outward * 20f + up * 8f - f * 4f;
                    look = t + up * 0.9f + f * 1.5f;
                    fov = 24f;
                    break;
                case Mode.Orbit:
                case Mode.Showcase:
                    if (mode == Mode.Showcase) yaw += 10f * dt;
                    else Orbit();
                    pos = t + Quaternion.Euler(pitch, target.eulerAngles.y + yaw, 0f) * new Vector3(0f, 0f, -dist) + up * 1.0f;
                    look = t + up * 1.0f;
                    transform.SetPositionAndRotation(pos, Quaternion.LookRotation(look - pos));
                    cam.fieldOfView = 50f;
                    return;
                default: pos = t - f * 5f + up * 2.8f; look = t + up * 1.2f + f * 2f; break;
            }
        }
        float k = 1f - Mathf.Exp(-damping * dt);
        transform.position = Vector3.Lerp(transform.position, pos, k);
        transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(look - transform.position), k);
        cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, fov, 1f - Mathf.Exp(-4f * dt));
    }

    void Orbit()
    {
        var mouse = Mouse.current;
        if (mouse == null) return;
        if (mouse.rightButton.isPressed || mouse.middleButton.isPressed)
        {
            var d = mouse.delta.ReadValue();
            yaw += d.x * 0.25f;
            pitch = Mathf.Clamp(pitch - d.y * 0.2f, -5f, 70f);
        }
        dist = Mathf.Clamp(dist - mouse.scroll.ReadValue().y * 0.004f, 1.8f, 15f);
    }

    public void Snap()
    {
        float d = damping;
        damping = 1000f;
        LateUpdate();
        damping = d;
        if (cam) cam.fieldOfView = mode == Mode.Broadcast ? 24f : mode == Mode.Head ? 70f : 50f;
    }
}
