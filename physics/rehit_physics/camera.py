"""针孔相机与四角点标定。参数按批量存：每一行是一台相机 (cx,cy,cz,yaw,pitch,roll,f)。"""
import numpy as np

W, H = 1920, 1080
REAR_POINTS = np.array([[0, -4.115, 0], [0, 4.115, 0], [23.77, -4.115, 0], [23.77, 4.115, 0]], float)


class Camera:
    def __init__(self, theta):
        self.th = np.atleast_2d(np.asarray(theta, float))

    @staticmethod
    def look_at(pos, target, f=1500.0):
        d = np.subtract(target, pos)
        return Camera([*pos, np.arctan2(d[1], d[0]), np.arctan2(-d[2], np.hypot(d[0], d[1])), 0.0, f])

    def project(self, P):
        """P: (N,M,3) -> 像素 (N,M,2)。"""
        t = self.th
        d = P - t[:, None, :3]
        cy, sy, cp, sp, cr, sr = (g(t[:, i])[:, None] for i in (3, 4, 5) for g in (np.cos, np.sin))
        a = cy*d[..., 0] + sy*d[..., 1]; left = -sy*d[..., 0] + cy*d[..., 1]
        fwd = cp*a - sp*d[..., 2]; up = sp*a + cp*d[..., 2]
        r, u = -left, up
        r, u = cr*r + sr*u, -sr*r + cr*u
        fwd = np.maximum(fwd, 0.1); f = t[:, 6:7]
        return np.stack([W/2 + f*r/fwd, H/2 - f*u/fwd], -1)


def calibrate(pix, points, theta_init, f_sigma=0.03, iters=8):
    """由 4 个角点的像素 (N,4,2) 解相机位置、朝向和焦距；焦距带 3% 先验（手机镜头参数大致已知）。"""
    n = len(pix); th = np.repeat(np.atleast_2d(theta_init), n, 0).astype(float); f0 = th[:, 6].copy()
    h = np.array([1e-3, 1e-3, 1e-3, 1e-5, 1e-5, 1e-5, 0.1]); P = np.repeat(points[None], n, 0)
    res = lambda q: np.concatenate([(Camera(q).project(P)-pix).reshape(n, -1)/2.0, ((q[:, 6]-f0)/(f_sigma*f0))[:, None]], 1)
    for _ in range(iters):
        r = res(th); J = np.stack([(res(th+h*e)-r)/h[i] for i, e in enumerate(np.eye(7))], -1)
        A = np.einsum("nki,nkj->nij", J, J); g = np.einsum("nki,nk->ni", J, r)
        D = np.einsum("nii->ni", A); A += 1e-6*np.eye(7)*D[:, None]
        th = th - np.linalg.solve(A, g[..., None])[..., 0]
    return Camera(th)
