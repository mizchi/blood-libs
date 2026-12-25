// bench/physics.blood の pyramid2 と pile2 を Box2D v3 で動かす。使い方: box2d <pyramid|pile> <N> <STEPS> <THREADS> [rest]
// rest を付けると、止まった物体を休ませる (スリープ)。
#include "box2d/box2d.h"
#include "clock.h"
#include <string.h>

static void fixed(b2WorldId w, float x, float y, float hx, float hy)
{
	b2BodyDef d = b2DefaultBodyDef();
	d.position = (b2Pos){x, y};
	b2ShapeDef s = b2DefaultShapeDef();
	b2Polygon box = b2MakeBox(hx, hy);
	b2CreatePolygonShape(b2CreateBody(w, &d), &s, &box);
}

static b2BodyId body(b2WorldId w, float x, float y, float angle, float hx, float hy)
{
	b2BodyDef d = b2DefaultBodyDef();
	d.type = b2_dynamicBody;
	d.position = (b2Pos){x, y};
	d.rotation = b2MakeRot(angle);
	b2ShapeDef s = b2DefaultShapeDef();
	b2Polygon box = b2MakeBox(hx, hy);
	b2BodyId id = b2CreateBody(w, &d);
	b2CreatePolygonShape(id, &s, &box);
	return id;
}

int main(int argc, char** argv)
{
	if (argc < 5 || argc > 6) return 2;
	int n = atoi(argv[2]), steps = atoi(argv[3]);
	b2WorldDef d = b2DefaultWorldDef();
	d.gravity = (b2Vec2){0, -10};
	d.enableSleep = argc == 6;
	d.workerCount = atoi(argv[4]);
	b2WorldId w = b2CreateWorld(&d);
	b2BodyId last = b2_nullBodyId;
	if (strcmp(argv[1], "pyramid") == 0)
	{
		fixed(w, 0, -1, 100, 1);
		for (int i = 0; i < n; i++)
			for (int j = i; j < n; j++) last = body(w, (i + 1) * 0.5f + (j - i) - n * 0.5f, i + 0.5f, 0, 0.5f, 0.5f);
	}
	else
	{
		fixed(w, 0, -1, 27, 1);
		fixed(w, -26, 200, 1, 200);
		fixed(w, 26, 200, 1, 200);
		for (int i = 0; i < n; i++) last = body(w, (i % 40) * 1.2f - 23.4f, (i / 40) * 1.2f + 1, (float)i, 0.5f, 0.3f);
	}
	double* ns = malloc(steps * sizeof *ns);
	for (int i = 0; i < steps; i++)
	{
		double t = now_ns();
		b2World_Step(w, 1.0f / 60, 4);
		ns[i] = now_ns() - t;
	}
	char name[64];
	snprintf(name, sizeof name, "rigid2.%s%d%s", argv[1], n, argc == 6 ? "+rest" : "");
	report(name, ns, steps, b2Body_GetPosition(last).y);
}
