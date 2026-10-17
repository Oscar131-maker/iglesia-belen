import axios, { type AxiosRequestConfig } from "axios";

export const axiosInstance = axios.create({
  baseURL: "/api/v1",
  withCredentials: true, // envia la cookie httpOnly refresh_token
});

let accessToken: string | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

axiosInstance.interceptors.request.use((config) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

// Reintento unico tras 401: solicita un nuevo access token con el refresh
// token (cookie httpOnly) y reintenta la peticion original.
axiosInstance.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      try {
        const { data } = await axiosInstance.post("/auth/refresh");
        setAccessToken(data.access_token);
        return axiosInstance(original);
      } catch {
        setAccessToken(null);
      }
    }
    return Promise.reject(error);
  }
);

export const customInstance = <T>(config: AxiosRequestConfig): Promise<T> =>
  axiosInstance(config).then((response) => response.data);
