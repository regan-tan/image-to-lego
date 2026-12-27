import { createClient } from "@supabase/supabase-js";
import { publicRuntimeConfig } from "../runtimeConfig";

const supabaseUrl = publicRuntimeConfig?.supabaseUrl ?? import.meta.env.VITE_SUPABASE_URL;
const supabasePublishableKey =
  publicRuntimeConfig?.supabasePublishableKey ?? import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;

export const supabase = supabaseUrl && supabasePublishableKey
  ? createClient(supabaseUrl, supabasePublishableKey, publicRuntimeConfig?.passwordOnly
    ? { auth: { detectSessionInUrl: false } }
    : undefined)
  : null;

export const isSupabaseConfigured = supabase !== null;
