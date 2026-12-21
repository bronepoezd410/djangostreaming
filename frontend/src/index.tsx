import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import App from './App';
import reportWebVitals from './reportWebVitals';
import { BrowserRouter } from 'react-router-dom';

import { API_ORIGIN } from "./config";
import { localRedirect } from "./localOrigin";

const redirect = localRedirect(window.location.href, API_ORIGIN);
if (redirect) {
  window.location.replace(redirect);
} else {
  const root = ReactDOM.createRoot(document.getElementById("root") as HTMLElement);
  root.render(
    <BrowserRouter>
      <App />
    </BrowserRouter>
  );
  reportWebVitals();
}
