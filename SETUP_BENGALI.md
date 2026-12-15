# ফ্যান্টাসি নেচার এআই স্টুডিও চালু করার নিয়ম

প্রথমে বিনা খরচে নমুনা ভিডিও বানান। এর জন্য কোনো API key লাগবে না। ব্যক্তিগত টোকেন কখনও চ্যাটে, কোডে, স্ক্রিনশটে বা লগে দেবেন না। এই রিপোজিটরি পাবলিক। ভিডিও, বিষয়, শিরোনাম এবং কাজের তথ্য অন্যরা দেখতে পারেন।

## ১। GitHub প্রস্তুত করুন

[Video-](https://github.com/rizuakhan12-creator/Video-) খুলুন। অন্য অ্যাকাউন্টে ব্যবহার করলে নতুন রিপোজিটরি বানিয়ে সব ফাইল আপলোড করুন। লুকানো .github ফোল্ডারটিও লাগবে। ডিফল্ট ব্রাঞ্চ main রাখুন। Settings → Actions → General থেকে GitHub Actions চালু করুন। ওয়ার্কফ্লোকে studio-state ব্রাঞ্চে লেখার অনুমতি দিতে হবে। এই ব্রাঞ্চটি প্রথম কাজের সময় তৈরি হবে। মুছবেন না। এখানে আগের ভিডিও ও প্রকাশের হিসাব থাকে।

Settings → Billing থেকে খরচের সীমা দেখুন। পেইড রানার, অতিরিক্ত স্টোরেজ বা স্বয়ংক্রিয় বিলিং চালু করবেন না। খরচ বন্ধ করার বাজেট নিয়ন্ত্রণ থাকলে ব্যবহার করুন।

## ২। প্রথম ভিডিও

১. [Generate Reels](https://github.com/rizuakhan12-creator/Video-/actions/workflows/generate-reels.yml) খুলুন। মোবাইলে বোতাম দেখা না গেলে ব্রাউজারের Desktop site চালু করুন।
২. Run workflow চাপুন। main, test, female এবং 60 বেছে আবার Run workflow চাপুন। ছোট পরীক্ষার জন্য 15 বাছতে পারেন।
৩. কাজ শেষ হলে সংশ্লিষ্ট রান খুলুন। নিচে Artifacts থেকে reel-সংখ্যা নামের ZIP ডাউনলোড করুন।
৪. ZIP খুলে reel.mp4 চালান। হিন্দি উচ্চারণ, সাবটাইটেল ও সংগীত শুনে দেখুন। plan.json ফাইলে ক্যাপশন ও দৃশ্যের বিবরণ পাবেন। test ভিডিও Facebook-এ প্রকাশ করা যায় না। ডিফল্টভাবে দুই দিন পরে ফাইলের মেয়াদ শেষ হয়।

## ৩। বিনামূল্যের পরিষেবা যাচাই করুন

[Google AI Studio](https://aistudio.google.com/apikey) খুলে বিলিংবিহীন প্রোজেক্ট বাছুন। Create API key দিয়ে নতুন চাবি তৈরি করুন। [মূল্যতালিকায়](https://ai.google.dev/gemini-api/docs/pricing) gemini-3.1-flash-lite আপনার দেশে বিনামূল্যে পাওয়া যাচ্ছে কি না দেখুন। ব্যক্তিগত তথ্য পাঠাবেন না।

[Cloudflare-এর নির্দেশিকা](https://developers.cloudflare.com/workers-ai/get-started/rest-api/) অনুসারে Workers Free অ্যাকাউন্টে Workers AI ব্যবহারের API token বানান। শুধু প্রয়োজনীয় অ্যাকাউন্ট ও অনুমতি বাছুন। Overview থেকে Account ID নিন। [মডেল](https://developers.cloudflare.com/workers-ai/models/flux-1-schnell/) এবং [ফ্রি সীমা](https://developers.cloudflare.com/workers-ai/platform/pricing/) দেখুন। Workers Paid বা পেইড বিলিং চালু থাকলে এগোবেন না। বিনামূল্যে পরিষেবা না পেলে test মোড ব্যবহার করুন।

## ৪। Secrets ও Variables

রিপোজিটরির Settings → Secrets and variables → Actions খুলুন। [GitHub-এর নিয়ম](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions) অনুসারে Secrets ট্যাবে New repository secret দিয়ে আলাদা করে যোগ করুন।

| নাম | কী রাখবেন |
|---|---|
| GEMINI_API_KEY | Google AI Studio-র চাবি |
| IMAGE_PROVIDER_API_KEY | Cloudflare Workers AI টোকেন |
| FACEBOOK_PAGE_ID | নির্দিষ্ট পেজের সংখ্যাযুক্ত আইডি |
| FACEBOOK_PAGE_ACCESS_TOKEN | ওই পেজের অ্যাক্সেস টোকেন |

ফেসবুকের শেষ দুটি পরে দিলেও চলবে। Variables ট্যাবে New repository variable দিয়ে CF_ACCOUNT_ID যোগ করুন। কোনো পেইড বিলিং নেই যাচাই করার পর FREE_ONLY_CONFIRMED এর মান true দিন। সফটওয়্যার নিজে আপনার বিলিং প্ল্যান দেখতে পায় না।

এবার Generate Reels থেকে generate-only চালান। ইচ্ছা করলে বিষয়, কণ্ঠ, সময় ও আলোর ধরন বেছে নিন। বিষয় ফাঁকা রাখলে স্বয়ংক্রিয়ভাবে বাছা হবে। ভিডিও ডাউনলোড করে দেখুন। প্রকাশের জন্য রানটির URL-এ /runs/ এর পরের সংখ্যাটি লিখে রাখুন। শুধু দেখার জন্য preview-only ব্যবহার করলে সেটি প্রকাশ করা যাবে না।

## ৫। Facebook পেজ যুক্ত করুন

১. [Meta for Developers](https://developers.facebook.com/apps/) থেকে Create App চাপুন। Facebook Login ও পেজ পরিচালনার সুবিধা যুক্ত করুন। পেজে আপনার CREATE_CONTENT কাজের অনুমতি দরকার।
২. [Graph API Explorer](https://developers.facebook.com/tools/explorer/) খুলে নিজের অ্যাপটি বাছুন। User Access Token নেওয়ার সময় pages_show_list, pages_read_engagement এবং pages_manage_posts অনুমোদন করুন। পেজটি বাছুন।
৩. GET দিয়ে `/me/accounts?fields=id,name,tasks,access_token` চালান। সঠিক পেজের নাম, id ও tasks মিলিয়ে নিন। সেই পেজের access_token এবং id উপরের দুটি Facebook Secret-এ রাখুন। User Token ব্যবহার করবেন না।
৪. [Token Debugger](https://developers.facebook.com/tools/debug/accesstoken/) দিয়ে মেয়াদ ও অনুমতি দেখুন। স্বয়ংক্রিয় কাজের জন্য Meta-র অনুমোদিত দীর্ঘমেয়াদি টোকেন পদ্ধতি অনুসরণ করুন। মেয়াদ ফুরোলে Secret বদলান। অ্যাপের বাইরের ব্যবহারকারীর জন্য Advanced Access, [App Review](https://developers.facebook.com/docs/app-review/) বা ব্যবসার যাচাই লাগতে পারে। অ্যাপ ড্যাশবোর্ডের শর্ত মানুন।
৫. [পেজের টোকেন](https://developers.facebook.com/docs/pages-api/getting-started/) এবং [Reels প্রকাশের নিয়ম](https://developers.facebook.com/docs/video-api/guides/reels-publishing/) পড়ুন। পেজের রিল সবার জন্য প্রকাশিত হয়। শেয়ারিং, ব্যবহারের অধিকার, AI লেবেল ও ক্যাপশন যাচাই করুন।

## ৬। প্রথম অনুমোদিত প্রকাশ

নিজের নিয়ন্ত্রিত পরীক্ষামূলক পেজ ব্যবহার করুন। প্রকাশ করতে রাজি হলে Variables-এ META_CONFIRMED এর মান true দিন। Actions → Review Reels → Run workflow খুলুন। generate-only রানটির সংখ্যাটি job ঘরে দিন। প্রকাশ করতে publish-approved-video বাছুন। বাতিল করতে reject বাছুন। প্রকাশের পর PUBLISHED ও পেজে পোস্ট মিলিয়ে দেখুন। নিশ্চিত না হলে নতুন ভিডিও আপলোড করবেন না। একই job ID দিয়ে আবার Review চালালে সংরক্ষিত ভিডিও আইডির অবস্থা পরীক্ষা হবে।

## ৭। সময়সূচি ও মোবাইল ড্যাশবোর্ড

SCHEDULE_ENABLED এর মান true দিলে ভারতীয় সময় দুপুর ১টা ও সন্ধ্যা ৭টায় একটি করে কাজ শুরু হওয়ার কথা। GitHub-এ দেরি হতে পারে। ফোন বন্ধ থাকলেও চলবে। ডিফল্টভাবে প্রকাশের আগে অনুমোদন লাগবে। সফল প্রকাশ পরীক্ষার পরেই স্বয়ংক্রিয় প্রকাশ চাইলে AUTO_PUBLISH এর মান true করুন এবং config/settings.json ফাইলে approval এর মান false করে main-এ সংরক্ষণ করুন। এই ফাইলেই দৈনিক সীমা, বিষয়, সাবটাইটেল ও সংগীত বদলানো যায়।

Settings → Pages → Source থেকে GitHub Actions বাছুন। PAGES_ENABLED এর মান true দিন। Actions → Dashboard → Run workflow চালান। সফল হলে দেখানো লিংকটি ফোনে খুলুন। সম্ভাব্য ঠিকানা [মোবাইল ড্যাশবোর্ড](https://rizuakhan12-creator.github.io/Video-/)। কাজ শেষ হলে তথ্য হালনাগাদ হয়। সেটিং বদলালে Dashboard আবার চালান। PUBLIC_COVERS এর মান true দিলে ছোট ছবি স্থায়ীভাবে পাবলিক Git ইতিহাসে থাকবে। বোতামগুলি GitHub-এ নিয়ে যাবে। পরিবর্তনের জন্য সাইন ইন করতে হবে।

## ৮। বন্ধ করা বা সমস্যা সমাধান

- জরুরি অবস্থায় EMERGENCY_STOP এর মান true দিন এবং Actions থেকে চলমান কাজ Cancel করুন। SCHEDULE_ENABLED ও AUTO_PUBLISH false করুন। আগে পাঠানো পোস্ট এতে মুছবে না। টোকেন ফাঁস হলে সঙ্গে সঙ্গে বাতিল করুন।
- QUOTA_EXHAUSTED হলে পরিষেবার ড্যাশবোর্ডে সীমা দেখুন। কোটা ফেরার পর generate-only একবার সফলভাবে চালালে পরিষেবার বিরতি উঠবে। সীমা এড়াতে নতুন অ্যাকাউন্ট বানাবেন না।
- ৪০১, ৪০৩ বা টোকেনের ত্রুটিতে Secret, অ্যাপের অনুমতি, পেজ ও মেয়াদ যাচাই করুন। studio-state লেখা না গেলে Actions-এর write অনুমতি ও ব্রাঞ্চের নিয়ম দেখুন।
- ভিডিওর সময় না মিললে নতুন করে Generate Reels চালান। একই রান পুনরায় চালালে নকল আটকাতে কাজ বন্ধ হবে। মেয়াদ পেরিয়ে গেলে পুরোনো আর্টিফ্যাক্ট প্রকাশ করা যাবে না।
- ড্যাশবোর্ডে পুরোনো তথ্য থাকলে Dashboard রান ও Pages deployment দেখুন। প্রকাশ অনিশ্চিত থাকলে আগে Meta Business Suite-এ যাচাই করুন।
