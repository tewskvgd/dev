'use client'

import { useState } from "react";

export default function Home() {
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [slowMessage, setSlowMessage] = useState("");
  const [file, setFile] = useState<File | null>(null);
  //const [videoUrl, setVideoUrl] = useState("");
  const [slowVideoUrl, setSlowVideoUrl] = useState("");

  const handleClick = async () => {
    if (!file) {
      setMessage("先に動画ファイルを選択してください。");
      return;
    }

    setLoading(true);
    setMessage("");
    setSlowMessage("");
    //setVideoUrl("");
    setSlowVideoUrl("");

    try {
      const formData = new FormData();
      formData.append("video", file);

      const response = await fetch("http://127.0.0.1:8000/analyze_video", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("サーバーエラー");
      }

      const data = await response.json();
      setMessage(data.message);
      setSlowMessage(data.slow_message);
      //setVideoUrl(data.video_url);
      setSlowVideoUrl(data.slow_video_url);

    } catch (error) {
      setMessage("APIの呼び出しに失敗しました。");
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-zinc-100">
      <div className="bg-white p-10 rounded-2xl shadow-xl text-center max-w-xl w-full">
        <h1 className="text-3xl font-bold text-zinc-800">
          ゴルフスイングAI
        </h1>

        <p className="mt-4 text-zinc-600">
          プロと自分のスイングを比較するアプリ
        </p>

        <input
          type="file"
          accept="video/*"
          onChange={(e) => {
            const selectedFile = e.target.files?.[0] ?? null;
            setFile(selectedFile);
          }}
          className="mt-6 w-full rounded-lg border border-zinc-300 px-4 py-2"
        />

        {file && (
          <p className="mt-2 text-zinc-600">
            選択中: {file.name}
          </p>
        )}

        {loading && (
          <p className="mt-4 text-zinc-600">
            解析中です...
          </p>
        )}

        {message && (
          <p className="mt-4 text-green-600">
            {message}
          </p>
        )}
          {slowMessage && (
          <p className="mt-2 text-green-600">
            {slowMessage}
          </p>
        )}

        {/* {videoUrl && (
          <div className="mt-6">
            <p className="mb-2 text-zinc-600">骨格付き動画</p>
            <video
              src={videoUrl}
              controls
              className="rounded-lg border border-zinc-300 w-full"
            />
          </div>
        )} */}
        {slowVideoUrl && (
          <div className="mt-6">
            <p className="mb-2 text-zinc-600">骨格付き1/8倍の速度動画</p>
            <video
              src={slowVideoUrl}
              controls
              className="rounded-lg border border-zinc-300 w-full"
            />
          </div>
        )}

        <button
          onClick={handleClick}
          disabled={loading}
          className="mt-6 px-6 py-2 bg-black text-white rounded-lg hover:bg-zinc-800 disabled:opacity-50"
        >
          {loading ? "解析中..." : "解析を始める"}
        </button>
      </div>
    </main>
  );
}