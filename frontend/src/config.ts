export const API_ORIGIN = (process.env.REACT_APP_API_URL || "http://localhost:8000").replace(/\/+$/, "");
export const SITE_KEY = process.env.REACT_APP_RECAPTCHA_SITE_KEY || "";

export const LOCAL_DEMO = process.env.REACT_APP_LOCAL_DEMO === "1" &&
  window.location.hostname === "localhost" && window.location.protocol === "http:";
