"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { onAuthStateChanged, signInWithPopup, GoogleAuthProvider, signOut, User } from "firebase/auth";
import { doc, setDoc, getDoc } from "firebase/firestore";
import { auth, db, firebaseConfigured } from "@/lib/firebase";

interface UserData {
  uid: string;
  email: string;
  name: string;
  role: string;
  createdAt: Date;
}

interface AuthContextType {
  user: User | null;
  userData: UserData | null;
  loading: boolean;
  loginWithGoogle: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

function buildFallbackUserData(firebaseUser: User): UserData {
  return {
    uid: firebaseUser.uid,
    email: firebaseUser.email || "",
    name: firebaseUser.displayName || "User",
    role: "admin",
    createdAt: new Date(),
  };
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [userData, setUserData] = useState<UserData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!auth) {
      setUser(null);
      setUserData(null);
      setLoading(false);
      return;
    }

    if (!db) {
      setUser(null);
      setUserData(null);
      setLoading(false);
      return;
    }

    const firestore = db;

    const unsubscribe = onAuthStateChanged(auth, async (firebaseUser) => {
      try {
        setUser(firebaseUser);

        if (firebaseUser) {
          const fallbackUserData = buildFallbackUserData(firebaseUser);
          setUserData(fallbackUserData);

          try {
            const userDocRef = doc(firestore, "users", firebaseUser.uid);
            const userDoc = await getDoc(userDocRef);

            if (userDoc.exists()) {
              setUserData({
                ...fallbackUserData,
                ...(userDoc.data() as Partial<UserData>),
              });
            }
          } catch (firestoreError) {
            console.warn("Firestore user profile lookup skipped:", firestoreError);
          }
        } else {
          setUserData(null);
        }
      } catch (error) {
        console.error("Auth state initialization failed:", error);
        setUser(null);
        setUserData(null);
      } finally {
        setLoading(false);
      }
    });

    return () => unsubscribe();
  }, []);

  const loginWithGoogle = async () => {
    if (!firebaseConfigured || !auth) {
      throw new Error("Firebase is not configured. Add the frontend environment variables to enable Google sign-in.");
    }

    if (!db) {
      throw new Error("Firestore is not configured. Add the frontend environment variables to enable Google sign-in.");
    }

    const firestore = db;

    const provider = new GoogleAuthProvider();
    const result = await signInWithPopup(auth, provider);
    const user = result.user;

    setUserData(buildFallbackUserData(user));

    try {
      const userDocRef = doc(firestore, "users", user.uid);
      const userDoc = await getDoc(userDocRef);

      if (!userDoc.exists()) {
        await setDoc(userDocRef, buildFallbackUserData(user));
      } else {
        setUserData({
          ...buildFallbackUserData(user),
          ...(userDoc.data() as Partial<UserData>),
        });
      }
    } catch (firestoreError) {
      console.warn("Firestore user profile write skipped:", firestoreError);
    }
  };

  const logout = async () => {
    if (!auth) {
      return;
    }
    await signOut(auth);
  };

  const value = {
    user,
    userData,
    loading,
    loginWithGoogle,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
