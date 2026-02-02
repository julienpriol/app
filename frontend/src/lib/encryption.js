// Client-side encryption utilities using Web Crypto API
// The server NEVER sees passwords in plain text

const ALGORITHM = 'AES-GCM';
const KEY_LENGTH = 256;
const IV_LENGTH = 12;

// Derive encryption key from master password
export async function deriveKey(masterPassword, salt) {
  const encoder = new TextEncoder();
  const passwordBuffer = encoder.encode(masterPassword);
  const saltBuffer = encoder.encode(salt);
  
  // Import password as key material
  const keyMaterial = await crypto.subtle.importKey(
    'raw',
    passwordBuffer,
    'PBKDF2',
    false,
    ['deriveKey']
  );
  
  // Derive AES key using PBKDF2
  const key = await crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: saltBuffer,
      iterations: 100000,
      hash: 'SHA-256'
    },
    keyMaterial,
    { name: ALGORITHM, length: KEY_LENGTH },
    false,
    ['encrypt', 'decrypt']
  );
  
  return key;
}

// Generate random IV
function generateIV() {
  return crypto.getRandomValues(new Uint8Array(IV_LENGTH));
}

// Convert ArrayBuffer to Base64
function bufferToBase64(buffer) {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.byteLength; i++) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

// Convert Base64 to ArrayBuffer
function base64ToBuffer(base64) {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes.buffer;
}

// Encrypt password (returns { encryptedPassword, iv } both as base64)
export async function encryptPassword(plainPassword, encryptionKey) {
  const encoder = new TextEncoder();
  const data = encoder.encode(plainPassword);
  const iv = generateIV();
  
  const encrypted = await crypto.subtle.encrypt(
    { name: ALGORITHM, iv },
    encryptionKey,
    data
  );
  
  return {
    encryptedPassword: bufferToBase64(encrypted),
    iv: bufferToBase64(iv)
  };
}

// Decrypt password
export async function decryptPassword(encryptedPassword, iv, encryptionKey) {
  try {
    const encryptedBuffer = base64ToBuffer(encryptedPassword);
    const ivBuffer = new Uint8Array(base64ToBuffer(iv));
    
    const decrypted = await crypto.subtle.decrypt(
      { name: ALGORITHM, iv: ivBuffer },
      encryptionKey,
      encryptedBuffer
    );
    
    const decoder = new TextDecoder();
    return decoder.decode(decrypted);
  } catch (error) {
    console.error('Decryption failed:', error);
    return null;
  }
}

// Generate a secure random password
export function generateSecurePassword(length = 20, options = {}) {
  const {
    includeUppercase = true,
    includeLowercase = true,
    includeNumbers = true,
    includeSymbols = true
  } = options;
  
  let chars = '';
  if (includeLowercase) chars += 'abcdefghijklmnopqrstuvwxyz';
  if (includeUppercase) chars += 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  if (includeNumbers) chars += '0123456789';
  if (includeSymbols) chars += '!@#$%^&*()_+-=[]{}|;:,.<>?';
  
  if (!chars) chars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  
  const array = new Uint32Array(length);
  crypto.getRandomValues(array);
  
  let password = '';
  for (let i = 0; i < length; i++) {
    password += chars[array[i] % chars.length];
  }
  
  return password;
}

// Store encryption key in session (more secure than localStorage)
let sessionKey = null;
let keySalt = null;

export function setSessionKey(key, salt) {
  sessionKey = key;
  keySalt = salt;
}

export function getSessionKey() {
  return sessionKey;
}

export function getKeySalt() {
  return keySalt;
}

export function clearSessionKey() {
  sessionKey = null;
  keySalt = null;
}

// Check if encryption is ready
export function isEncryptionReady() {
  return sessionKey !== null;
}
