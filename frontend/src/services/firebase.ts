import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';
import { getFirestore } from 'firebase/firestore';
import { getStorage } from 'firebase/storage';

const firebaseConfig = {
  apiKey: "AIzaSyDRbuNbZIuCBxAVtwtO05iPX1OQiQ6_KA0",
  authDomain: "csoam-7381f.firebaseapp.com",
  projectId: "csoam-7381f",
  storageBucket: "csoam-7381f.firebasestorage.app",
  messagingSenderId: "798142137365",
  appId: "1:798142137365:web:4c841d757c7c992944fa1c",
  measurementId: "G-YV9KXW1HF2"
};

export const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);
export const storage = getStorage(app);
