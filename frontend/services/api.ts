// services/api.ts — Axios instance and API functions for FinGuard AI

import axios from "axios";
import type { TransactionInput, PredictResult, Transaction } from "@/types";

const DEFAULT_REMOTE_API = "https://finguard-ai-tiy7.onrender.com";
const API_BASE_URL =
    process.env.NEXT_PUBLIC_API_BASE_URL ||
    (typeof window !== "undefined" && window.location.hostname === "localhost"
        ? "http://localhost:8000"
        : DEFAULT_REMOTE_API);

const api = axios.create({
    baseURL: API_BASE_URL,
    headers: { "Content-Type": "application/json" },
    timeout: 15000,
});

export function getApiErrorMessage(error: unknown, fallback = "Request failed. Please try again."): string {
    if (axios.isAxiosError(error)) {
        const responseData = error.response?.data as any;
        const structuredMessage = responseData?.error?.message || responseData?.detail;
        if (typeof structuredMessage === "string" && structuredMessage.trim()) {
            return structuredMessage;
        }

        if (error.code === "ECONNABORTED") {
            return "The request timed out. Please try again.";
        }

        if (!error.response) {
            return "Could not reach the server. Please check your network and try again.";
        }
    }

    if (error instanceof Error && error.message.trim()) {
        return error.message;
    }

    return fallback;
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function withRetry<T>(operation: () => Promise<T>, maxRetries = 2): Promise<T> {
    let lastError: unknown;
    for (let attempt = 0; attempt <= maxRetries; attempt++) {
        try {
            return await operation();
        } catch (error: any) {
            lastError = error;
            const status = error?.response?.status;
            const retryable = !status || status >= 500 || status === 429;
            if (!retryable || attempt === maxRetries) break;
            await sleep(400 * (attempt + 1));
        }
    }
    throw lastError;
}

/** Send a transaction to the ML model for fraud prediction. */
export async function predictFraud(data: TransactionInput): Promise<PredictResult> {
    const response = await withRetry(() => api.post<PredictResult>("/predict", data));
    return response.data;
}

/** Retrieve all past transactions sorted by most recent first. */
export async function getTransactions(): Promise<Transaction[]> {
    const response = await withRetry(() => api.get<Transaction[]>("/transactions"));
    return response.data;
}

/** Block a fraudulent transaction by ID. */
export async function blockTransaction(id: number): Promise<Transaction> {
    const response = await withRetry(() => api.patch<Transaction>(`/transactions/${id}/block`));
    return response.data;
}

/** Start backend transaction simulator loop. */
export async function startSimulator(): Promise<{ running: boolean; message: string }> {
    const response = await withRetry(() => api.post<{ running: boolean; message: string }>("/simulator/start"));
    return response.data;
}

/** Stop backend transaction simulator loop. */
export async function stopSimulator(): Promise<{ running: boolean; message: string }> {
    const response = await withRetry(() => api.post<{ running: boolean; message: string }>("/simulator/stop"));
    return response.data;
}

export default api;
