using UnityEngine;
using UnityEngine.InputSystem;

/// Mode kamera (PLAN §6.2): ikut belakang, samping, depan, orbit (mouse), overview stadion, showcase (menu).
/// Pakai unscaled time supaya tetap halus saat slow-motion.
public class CameraRig : MonoBehaviour
{
    public enum Mode { Follow, Side, Front, Orbit, Overview, Showcase }
    public static readonly string[] ModeNames = { "Ikut belakang", "Samping", "Depan", "Orbit (drag mouse)", "Overview", "Showcase" };

    public Transform target;
    public Mode mode = Mode.Showcase;
    public float damping = 6f;

    float yaw = 60f, pitch = 12f, dist = 4.5f;

    public void Cycle() => mode = (Mode)(((int)mode + 1) % 5);

    void LateUpdate()
    {
        float dt = Time.unscaledDeltaTime;
        Vector3 pos, look;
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
                case Mode.Orbit:
                case Mode.Showcase:
                    if (mode == Mode.Showcase) yaw += 10f * dt;
                    else Orbit();
                    pos = t + Quaternion.Euler(pitch, target.eulerAngles.y + yaw, 0f) * new Vector3(0f, 0f, -dist) + up * 1.0f;
                    look = t + up * 1.0f;
                    transform.SetPositionAndRotation(pos, Quaternion.LookRotation(look - pos));
                    return;
                default: pos = t - f * 5f + up * 2.8f; look = t + up * 1.2f + f * 2f; break;
            }
        }
        float k = 1f - Mathf.Exp(-damping * dt);
        transform.position = Vector3.Lerp(transform.position, pos, k);
        transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(look - transform.position), k);
    }

    void Orbit()
    {
        var mouse = Mouse.current;
        if (mouse == null) return;
        if (mouse.leftButton.isPressed || mouse.rightButton.isPressed)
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
    }
}
