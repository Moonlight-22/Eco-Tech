import { useEffect, useRef } from "react";
import { Outlet, useLocation } from "react-router-dom";

export default function PageTransition() {
  const location = useLocation();
  const mainRef = useRef(null);

  useEffect(() => {
    const scroller = mainRef.current?.closest(".app-main") || window;
    if (scroller === window) {
      window.scrollTo({ top: 0, behavior: "smooth" });
    } else {
      scroller.scrollTo({ top: 0, behavior: "smooth" });
    }
  }, [location.pathname]);

  return (
    <div
      ref={mainRef}
      key={location.pathname}
      className="page-transition"
    >
      <Outlet />
    </div>
  );
}
