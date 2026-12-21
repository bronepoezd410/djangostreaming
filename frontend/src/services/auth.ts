import { API_ORIGIN, SITE_KEY } from "../config";
import axios, { AxiosError } from "axios";

const API_URL = `${API_ORIGIN}/api/`;

// Подключаем reCAPTCHAа
declare global {
    interface Window {
        grecaptcha: any;
    }
}

export const login = async (username: string, password: string) => {
    try {
        // Проверяем, доступен ли grecaptcha
        if (!window.grecaptcha) {
            throw new Error("reCAPTCHA не загружен. Проверьте подключение или Site Key.");
        }

        // Получаем reCAPTCHA токен
        const recaptchaToken = await new Promise<string>((resolve, reject) => {
            window.grecaptcha.ready(() => {
                window.grecaptcha
                    .execute(SITE_KEY, { action: "login" })
                    .then((token: string) => {
                        resolve(token);
                    })
                    .catch((error: any) => {
                        reject(new Error("Ошибка reCAPTCHA: " + (error?.message || error || "Неизвестная ошибка")));
                    });
            });
        });

        const response = await axios.post(`${API_URL}token/`, {
            username,
            password,
            recaptcha_token: recaptchaToken,
        });
        localStorage.setItem("access", response.data.access);
        localStorage.setItem("refresh", response.data.refresh);
        localStorage.setItem("username", username);
        return response.data;
    } catch (error: unknown) {
        if (axios.isAxiosError(error)) {
            throw { status: error.response?.status, data: error.response?.data };
        } else {
            throw { status: null, data: { error: (error as Error).message || "Ошибка сети. Попробуйте снова." } };
        }
    }
};

export const register = async (username: string, email: string, password: string, password2: string) => {
    try {
        // Проверяем, доступен ли grecaptcha
        if (!window.grecaptcha) {
            throw new Error("reCAPTCHA не загружен. Проверьте подключение или Site Key.");
        }

        // Получаем reCAPTCHA токен
        const recaptchaToken = await new Promise<string>((resolve, reject) => {
            window.grecaptcha.ready(() => {
                window.grecaptcha
                    .execute(SITE_KEY, { action: "register" })
                    .then((token: string) => {
                        resolve(token);
                    })
                    .catch((error: any) => {
                        reject(new Error("Ошибка reCAPTCHA: " + (error?.message || error || "Неизвестная ошибка")));
                    });
            });
        });

        const response = await axios.post(`${API_URL}register/`, {
            username,
            email,
            password,
            password2,
            recaptcha_token: recaptchaToken,
        });
        localStorage.setItem("access", response.data.access);
        localStorage.setItem("refresh", response.data.refresh);
        localStorage.setItem("username", username);
        return response.data;
    } catch (error: unknown) {
        if (axios.isAxiosError(error)) {
            throw { status: error.response?.status, data: error.response?.data };
        } else {
            throw { status: null, data: { error: (error as Error).message || "Ошибка сети. Попробуйте снова." } };
        }
    }
};

export const refreshToken = async () => {
    const refresh = localStorage.getItem("refresh");
    if (!refresh) return null;
    try {
        const response = await axios.post(`${API_URL}token/refresh/`, { refresh });
        localStorage.setItem("access", response.data.access);
        return response.data.access;
    } catch (error: unknown) {
        throw error;
    }
};