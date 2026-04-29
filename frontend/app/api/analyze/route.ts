export async function POST(request: Request) {
  const formData = await request.formData();
  const file = formData.get("video") as File | null;

  if (!file) {
    return Response.json(
      { message: "動画ファイルがありません。" },
      { status: 400 }
    );
  }

  return Response.json({
    message: `動画ファイル「${file.name}」を受け取りました。`,
  });
}